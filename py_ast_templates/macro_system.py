import ast
import copy
import textwrap
from .core import Placeholder, _pptms_qqb_internal_call, ast_template, structure_template
from .transformer import ContextSplicer

from ast import unparse
import inspect
from functools import wraps
from typing import List, Any, Callable, Dict, Tuple, Union, Optional, Type
import time

from .context import get_global_macro_context, _current_macro_context, MacroContext as GlobalMacroContext
from .registry import template_registry, TemplateMacroRegistry, macro_template, macro_template_class, create_isolated_registry
from .hygiene import UniqueName, gensym, _HygienicSubstituter
from .debug import MacroDebugInfo, MacroExpansion, SourceLocation, SourceReference, MacroContext

from .quoting import (
    AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK, quasi_quote_literal, _evaluate_ast_node,
    _handle_function_call_arg, _handle_list_arg, _handle_name_arg, _handle_ast_node_arg,
    ManipulableASTNodes
)

# Import quasi_quote utilities
from .quasi_quote_utils import handle_quasi_quote_literal

from .meta import MetaMacroTransformer, meta_macro_registry

# --- NEW IMPORTS FOR REFACTORING ---
from .quasi_quote_utils import handle_quasi_quote_literal

# Import helper classes directly instead of individual functions to avoid circular imports
from .macro_execution_logic import _MacroExecutionLogic
from .macro_ast_visitors import MacroASTVisitors
from .macro_helpers import _MacroHelpers
# --- END NEW IMPORTS ---


# --- Macro Processing Logic ---


class MacroExpander(ast.NodeTransformer):
    """
    Expands macro calls in the AST according to the PPTMS specification.
    """
    def __init__(self, global_context: Dict[str, Any] = None, local_context: Dict[str, Any] = None, filepath: str = "<string>", macro_registry: TemplateMacroRegistry = None):
        # Use provided registry, or current module registry, or fall back to global registry
        if macro_registry is not None:
            self.macro_registry = macro_registry
        else:
            from .registry import get_current_module_registry
            current_module_registry = get_current_module_registry()
            self.macro_registry = current_module_registry if current_module_registry is not None else template_registry
        # self.source_map = [] # Original line, can be removed or repurposed
        self.global_context = global_context if global_context is not None else {}
        self.local_context = local_context if local_context is not None else {}
        self.macro_context = GlobalMacroContext() # Initialize the MacroContext

        # --- New for Source Map ---
        self.filepath = filepath
        # Stores (generated_start_lineno, original_filepath, original_lineno, macro_name)
        self.macro_call_locations: List[Tuple[int, str, int, str]] = []
        self.current_generated_lineno = 1 # Tracks the current line number in the output code
        # --- End New for Source Map ---

        self.current_macro_accumulator = [] # Initialize accumulator here
        
        self.debug_info = MacroDebugInfo()
        
        # Initialize extension macro transformers
        # Moved imports here to potentially resolve circular dependency
        from .extension_macro import ExtensionMacroTransformer, extension_macro_registry
        from .generic_extension_macro import GenericExtensionMacroTransformer, generic_extension_registry
        self.extension_macro_transformer = ExtensionMacroTransformer(extension_macro_registry)
        self.generic_extension_transformer = GenericExtensionMacroTransformer(generic_extension_registry)
        
        # Initialize MetaMacroTransformer
        from .meta import MetaMacroTransformer, meta_macro_registry # Ensure this is imported here too
        self.meta_macro_transformer = MetaMacroTransformer(meta_macro_registry) # NEW LINE

        # --- NEW: Initialize helper classes ---
        self._macro_execution_logic = _MacroExecutionLogic(self) # Pass self to access MacroExpander's state
        self._macro_ast_visitors = MacroASTVisitors(self) # Pass self for AST visiting context
        self._macro_helpers = _MacroHelpers(self) # Pass self for helper functions
        # --- END NEW ---

        # Expose common utilities for macro execution environment
        self.gensym = gensym
        self.UniqueName = UniqueName
        self.Placeholder = Placeholder
        self.macro_template = macro_template
        self.macro_template_class = macro_template_class
        self._pptms_qqb_internal_call = _pptms_qqb_internal_call
        self.get_global_macro_context = get_global_macro_context
        self.quasi_quote_literal = quasi_quote_literal
        self.ManipulableASTNodes = ManipulableASTNodes
        self.enhance = lambda nodes: ManipulableASTNodes(nodes)
        self._evaluate_ast_node = _evaluate_ast_node
        self._handle_function_call_arg = _handle_function_call_arg
        self._handle_list_arg = _handle_list_arg
        self._handle_name_arg = _handle_name_arg
        self._handle_ast_node_arg = _handle_ast_node_arg
        self.SourceLocation = SourceLocation # Expose for macro_execution_logic

    @property
    def source_map(self):
        """Create a SourceMap from macro_call_locations for debugging purposes."""
        from .source_map import SourceMap, SourceMapEntry
        
        # Convert macro_call_locations to SourceMapEntry objects
        entries = []
        for generated_line, original_filepath, original_line, macro_name in self.macro_call_locations:
            entry = SourceMapEntry(
                template_name=macro_name,
                template_line=original_line,
                generated_line=generated_line,
                template_file=original_filepath
            )
            entries.append(entry)
        
        # Create and return a SourceMap with the entries
        source_map = SourceMap()
        source_map._entries = entries
        return source_map

    @classmethod
    def create_with_timeout(cls, timeout: Optional[float] = 30.0, **kwargs) -> 'MacroExpander':
        """
        Create a MacroExpander with a default timeout for macro expansion. 
        
        Args:
            timeout: Default timeout in seconds (default 30 seconds)
            **kwargs: Additional arguments to pass to MacroExpander constructor
        """
        expander = cls(**kwargs)
        expander.default_timeout = timeout
        return expander

    def _record_source_map_for_expansion(self, expanded_nodes: List[ast.AST], macro_name: str, fallback_line: int):
        """
        Record source map entries for expanded nodes.
        For nodes from quasi_quote_literal, use their preserved line numbers.
        For other nodes, use the fallback line (usually the macro call line).
        
        Args:
            expanded_nodes: List of AST nodes that were expanded
            macro_name: Name of the macro that generated these nodes
            fallback_line: Line number to use if no preserved line info (usually macro call line)
        """
        starting_generated_lineno = self.current_generated_lineno
        
        # For each top-level expanded node, check if it has line number information
        for i, node in enumerate(expanded_nodes):
            generated_line = starting_generated_lineno + i
            
            # Try to get the most specific line number for this node
            template_line = getattr(node, '_template_source_line', None)
            if template_line is None:
                if hasattr(node, 'lineno') and node.lineno is not None:
                    template_line = node.lineno
                else:
                    template_line = fallback_line
            
            # Create an entry for this generated line
            self.macro_call_locations.append((
                generated_line,
                self.filepath,
                template_line,
                macro_name
            ))
            
            # If this is a function definition, also map its body lines
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                # The function definition itself is on generated_line
                # The body statements follow
                body_gen_offset = 1  # Offset from the function definition line
                for body_stmt in node.body:
                    stmt_template_line = getattr(body_stmt, '_template_source_line', None)
                    if stmt_template_line is None:
                        if hasattr(body_stmt, 'lineno') and body_stmt.lineno is not None:
                            stmt_template_line = body_stmt.lineno
                        else:
                            stmt_template_line = fallback_line
                    
                    self.macro_call_locations.append((
                        generated_line + body_gen_offset,
                        self.filepath,
                        stmt_template_line,
                        macro_name
                    ))
                    body_gen_offset += 1
        
        # Update the current generated line counter
        self.current_generated_lineno += len(expanded_nodes)

    def expand_macros(self, source_code: str, global_context: Dict[str, Any] = None, local_context: Dict[str, Any] = None, timeout: Optional[float] = None, decorator_metadata: Optional[Dict[str, Any]] = None) -> Tuple[str, MacroDebugInfo]:
        """
        Expand macros in the source code with optional timeout protection.
        
        Args:
            source_code: The source code to expand macros in
            global_context: Global execution context
            local_context: Local execution context
            timeout: Maximum time in seconds for macro expansion (None for no timeout)
            decorator_metadata: Metadata about decorators applied to the function being transformed
        """
        global _current_macro_context
        _current_macro_context = self.macro_context # Set the global context for this expansion
        self.source_code = source_code # Store the source code for debugging

        tree = ast.parse(source_code, filename=self.filepath) # Pass filename to ast.parse

        # --- New for Source Map ---
        self.macro_call_locations = [] # Reset for each expansion
        self.current_generated_lineno = 1 # Reset for each expansion
        self._in_top_level_module = False # Track if we're in top-level expansion
        # --- End New for Source Map ---

        # The dictionary that will be mutated by macro execution
        # If a global_context is provided, use it directly. Otherwise, use the instance's global_context.
        # This ensures that changes made by macros are reflected in the caller's global_context.
        if global_context is not None:
            self._current_macro_exec_globals = global_context
        else:
            self._current_macro_exec_globals = self.global_context
        
        # Merge local_context into the execution globals
        if local_context is not None:
            self._current_macro_exec_globals.update(local_context)
        
        self._current_macro_exec_globals['__builtins__'] = __builtins__

        # Store effective contexts for use in _resolve_macro_name
        # These should now point to the same dictionary as _current_macro_exec_globals
        self._effective_global_context = self._current_macro_exec_globals
        self._effective_local_context = self._current_macro_exec_globals # For simplicity, treat local as merged into global for macro execution. 
                                                                        # If true local scope is needed, this would require a more complex solution.

        # Apply timeout if specified
        start_time = time.time() if timeout is not None else None
        
        # Track number of transformations to prevent infinite loops
        transformation_count = 0
        max_transformations = 100  # Prevent infinite transformation loops

        # Use a custom visitor that tracks transformation count
        class CountingVisitor(ast.NodeTransformer):
            def __init__(self, parent_expander, start_time, timeout):
                self.parent_expander = parent_expander
                self.start_time = start_time
                self.timeout = timeout
                self.transformation_count = 0
                self.max_transformations = max_transformations

            def visit(self, node):
                if self.timeout is not None:
                    elapsed = time.time() - self.start_time
                    if elapsed > self.timeout:
                        raise TimeoutError(f"Macro expansion timed out after {self.timeout} seconds")
                
                self.transformation_count += 1
                if self.transformation_count > self.max_transformations:
                    raise RuntimeError(f"Too many transformations ({self.transformation_count}), possible infinite loop detected")
                
                return super().visit(node)
                
        # Create a special visitor for our transformation
        class MacroExpanderVisitor(ast.NodeTransformer):
            def __init__(self, parent_expander):
                self.parent_expander = parent_expander
                self.transformation_count = 0

            def visit(self, node):
                self.transformation_count += 1
                if self.transformation_count > max_transformations:
                    raise RuntimeError(f"Too many transformations ({self.transformation_count}), possible infinite loop detected")
                
                # Check for timeout if applicable
                if start_time is not None:
                    elapsed = time.time() - start_time
                    if elapsed > timeout:
                        raise TimeoutError(f"Macro expansion timed out after {timeout} seconds")
                
                return super().visit(node)
        
        visitor = MacroExpanderVisitor(self)
        # We'll use our own visit method but with timeout checking
        transformed_tree = self.visit(tree)

        # Phase 2: Run ContextSplicer iteratively for hygiene enforcement
        splicer = ContextSplicer()
        max_iterations = 10 # Prevent infinite loops
        for iteration in range(max_iterations):
            splicer.changes_made = False
            transformed_tree = splicer.visit(transformed_tree)
            if not splicer.changes_made:
                break
            
            # Check timeout during splicer iterations
            if start_time is not None:
                elapsed = time.time() - start_time
                if elapsed > timeout:
                    raise TimeoutError(f"ContextSplicer iteration timed out after {timeout} seconds")
        else:
            raise RuntimeError("ContextSplicer did not converge after maximum iterations.")

        _current_macro_context = None # Clear the global context after expansion
        
        # Ensure all nodes in the final tree have location information before unparsing
        ast.fix_missing_locations(transformed_tree)
        self._macro_helpers.sanitize_locations(transformed_tree)
        
        expanded_code = unparse(transformed_tree)

        # Clean up temporary attributes
        if hasattr(self, '_effective_global_context'):
            delattr(self, '_effective_global_context')
        if hasattr(self, '_effective_local_context'):
            delattr(self, '_effective_local_context')

        return expanded_code, self.debug_info # Return the expanded code and the debug information

    def expand_macros_with_timeout(self, source_code: str, global_context: Dict[str, Any] = None, local_context: Dict[str, Any] = None, timeout: Optional[float] = None, decorator_metadata: Optional[Dict[str, Any]] = None) -> Tuple[str, List[Tuple[int, str, int, str]]]:
        """
        Expand macros with default timeout if none is specified.
        
        Args:
            source_code: The source code to expand macros in
            global_context: Global execution context
            local_context: Local execution context
            timeout: Maximum time in seconds for macro expansion (uses default if None)
            decorator_metadata: Metadata about decorators applied to the function being transformed
        """
        if timeout is None and hasattr(self, 'default_timeout'):
            timeout = self.default_timeout
        return self.expand_macros(source_code, global_context, local_context, timeout, decorator_metadata)

    def expand_and_execute(self, source_code: str, global_context: Dict[str, Any] = None, local_context: Dict[str, Any] = None, debug_mode: bool = False, direct_ast_debug: bool = False, expansion_id: str = None) -> Tuple[str, Dict[str, Any], Dict[str, Any]]:
        """
        Expand macros and execute the resulting code.
        Line number preservation is active for debugging purposes.
        
        Args:
            source_code: The source code to expand macros in
            global_context: Global execution context
            local_context: Local execution context
            debug_mode: Whether to enable debug source file generation (intermediate file mode)
            direct_ast_debug: Whether to enable direct AST debugging mode (compile from AST without intermediate files)
            expansion_id: Optional unique identifier for this expansion
            
        Returns:
            Tuple of (expanded_code, globals_dict, locals_dict)
        """
        # Store debug modes for use in other methods
        self.debug_mode = debug_mode
        self.direct_ast_debug = direct_ast_debug
        
        # For direct AST debugging or when we need line number preservation, parse and transform AST directly
        if direct_ast_debug:
            import ast
            from ast import unparse
            
            # Store the source code for debugging (needed by _prepare_execution_environment)
            self.source_code = source_code
            
            # Parse the original source code into an AST
            original_tree = ast.parse(source_code, filename=self.filepath)
            
            # Expand the macros by visiting the AST directly
            expanded_tree = self.visit(original_tree)
            
            # Get the expanded code as a string for debugging and return purposes
            expanded_code = unparse(expanded_tree)
        elif debug_mode:
            import ast
            from ast import unparse
            
            # Store the source code for debugging (needed by _prepare_execution_environment)
            self.source_code = source_code
            
            # Parse the original source code into an AST
            original_tree = ast.parse(source_code, filename=self.filepath)
            
            # Expand the macros by visiting the AST directly
            expanded_tree = self.visit(original_tree)
            
            # Get the expanded code as a string for debugging and return purposes
            expanded_code = unparse(expanded_tree)
        else:
            # Expand the macros using the original method for normal mode
            expanded_code, source_map = self.expand_macros(source_code, global_context, local_context)
        
        # Handle file-based debug mode - create debug source files
        if debug_mode:
            try:
                from .debugging_extension import macro_debugger
                # Extract function names from the expanded code (simple heuristic)
                import re
                function_names = re.findall(r'def\s+(\w+)', expanded_code)
                if function_names:
                    # Use the first function name for the debug file
                    function_name = function_names[0]
                    debug_file_path = macro_debugger.create_debug_source(
                        function_name, expanded_code, self.filepath, 1, expansion_id
                    )
                    filename = debug_file_path
                    
                    # Get the line offset for debugging
                    header_lines = macro_debugger.get_line_offset(debug_file_path)
                    
                    # Store debug info for use in macro execution
                    self._debug_info = {
                        'file_path': debug_file_path,
                        'header_lines': header_lines,
                        'function_name': function_name
                    }
                    
                    # For debug mode, we want to compile the code with the adjusted line numbers
                    # by adding empty lines to match the header offset
                    # This ensures that when the code is compiled, the line numbers match
                    adjusted_code = '\n' * header_lines + expanded_code
                    
                    # Use the debug file for compilation
                    compiled_code = macro_debugger.compile_with_debug_source(
                        adjusted_code, debug_file_path, function_name
                    )
                else:
                    # Use the original filepath even when debug files aren't created
                    filename = self.filepath if hasattr(self, 'filepath') and self.filepath else '<macro_expanded>'
                    compiled_code = compile(expanded_code, filename, 'exec')
            except Exception as e:
                # Fallback if debugging extension is not available
                filename = self.filepath if hasattr(self, 'filepath') and self.filepath else '<macro_expanded>'
                compiled_code = compile(expanded_code, filename, 'exec')
        elif direct_ast_debug:
            # For direct AST compilation, use the already expanded AST tree
            # The tree already contains properly handled line numbers from visiting the original AST
            # But we need to ensure there are no invalid line number ranges
            
            # Fix any invalid line number ranges in the AST
            def fix_line_ranges(node):
                """Ensure that end_lineno >= lineno for all nodes."""
                for n in ast.walk(node):
                    if hasattr(n, 'lineno') and hasattr(n, 'end_lineno') and n.end_lineno is not None:
                        if n.end_lineno < n.lineno:
                            n.end_lineno = n.lineno
                    # Also ensure that all line numbers are positive
                    if hasattr(n, 'lineno') and n.lineno < 1:
                        n.lineno = 1
                    if hasattr(n, 'end_lineno') and n.end_lineno is not None and n.end_lineno < 1:
                        n.end_lineno = 1 if not hasattr(n, 'lineno') else max(1, n.lineno)
            
            fix_line_ranges(expanded_tree)
            
            file_path_for_compilation = self.filepath if hasattr(self, 'filepath') and self.filepath else __file__
            compiled_code = compile(expanded_tree, file_path_for_compilation, 'exec')
        else:
            # For normal mode, we can use <macro_expanded> as a fallback
            filename = self.filepath if hasattr(self, 'filepath') and self.filepath else '<macro_expanded>'
            
            compiled_code = compile(expanded_code, filename, 'exec')
        
        # Set up execution context
        exec_globals = global_context if global_context is not None else self.global_context.copy()
        exec_locals = local_context if local_context is not None else {}
        
        # Ensure __builtins__ is available
        if '__builtins__' not in exec_globals:
            exec_globals['__builtins__'] = __builtins__
        
        # Execute the code
        exec(compiled_code, exec_globals, exec_locals)
        
        return expanded_code, exec_globals, exec_locals

    # --- Delegated AST Visiting Methods ---
    def visit(self, node):
        """Override the visit method to delegate to MacroASTVisitors."""
        return self._macro_ast_visitors.visit(node)
        
    def generic_visit(self, node):
        """Override the generic_visit method to delegate to MacroASTVisitors."""
        return self._macro_ast_visitors.generic_visit(node)

    # Add other required visit methods that delegate to the helper classes
    def visit_Module(self, node: ast.Module) -> ast.Module:
        return self._macro_ast_visitors.visit_Module(node)

    def visit_Expr(self, node: ast.Expr) -> Union[ast.Expr, List[ast.AST]]:
        return self._macro_ast_visitors.visit_Expr(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> Union[ast.FunctionDef, List[ast.AST]]:
        return self._macro_ast_visitors.visit_FunctionDef(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> Union[ast.AsyncFunctionDef, List[ast.AST]]:
        return self._macro_ast_visitors.visit_AsyncFunctionDef(node)

    def visit_With(self, node: ast.With) -> Union[ast.With, List[ast.AST]]:
        return self._macro_ast_visitors.visit_With(node)
    
    # --- Helper Methods for Tests ---
    def _find_accumulator_block_body(self, macro_func_def: ast.FunctionDef, macro_name: str) -> List[ast.AST]:
        """Find the body of the AST_ACCUMULATOR_BLOCK within a macro function's AST."""
        return self._macro_execution_logic.find_accumulator_block_body(macro_func_def, macro_name)
    
    def _replace_placeholders_in_ast(self, node: ast.AST) -> ast.AST:
        """Replace placeholder values in AST nodes with their actual values."""
        return self._macro_helpers.replace_placeholders_in_ast(node)
    # --- End Delegated Methods ---