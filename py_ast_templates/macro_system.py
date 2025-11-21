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

from .meta import MetaMacroTransformer, meta_macro_registry # Add this import

# --- Macro Processing Logic ---

class QuasiQuoteBlockLineInjector(ast.NodeTransformer):
    """
    Injects the source line number into QUASI_QUOTE_BLOCK calls.
    This allows QUASI_QUOTE_BLOCK to tag generated nodes with their origin line.
    """
    def visit_Call(self, node):
        # Check if it's a call to QUASI_QUOTE_BLOCK
        if isinstance(node.func, ast.Name) and node.func.id == 'QUASI_QUOTE_BLOCK':
            # Create the keyword argument _source_line=node.lineno
            # node.lineno is expected to be the correct absolute line number
            # because this transformer is run after line number adjustment.
            if hasattr(node, 'lineno'):
                keyword = ast.keyword(
                    arg='_source_line',
                    value=ast.Constant(value=node.lineno)
                )
                node.keywords.append(keyword)
        return self.generic_visit(node)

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
                generated_line=generated_line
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

    def _prepare_execution_environment(self, macro_func: Callable, user_args: Dict[str, Any], macro_def_lineno: int = 0) -> Dict[str, Any]:
        # Use effective contexts if they were passed to expand_macros
        effective_global_context = getattr(self, '_effective_global_context', self.global_context)
        effective_local_context = getattr(self, '_effective_local_context', self.local_context)
        
        # Use the effective global context directly to maintain state between macro calls
        # This is the key: we don't copy it, we modify the original to preserve changes between macros
        exec_globals = effective_global_context if effective_global_context is not None else {}
        
        # Add local context (but don't copy it since it might be part of the global context)
        if effective_local_context:
            exec_globals.update(effective_local_context)
        
        # Add user arguments (highest precedence)
        if user_args:
            exec_globals.update(user_args)
        
        # Add required built-ins and utilities
        exec_globals.update({
            'ast': ast,
            'gensym': gensym,
            'UniqueName': UniqueName,
            'Placeholder': Placeholder,
            'macro_template': macro_template,
            'macro_template_class': macro_template_class, # Add macro_template_class here
            '_pptms_qqb_internal_call': _pptms_qqb_internal_call, # Add the internal QQB call helper
            '__builtins__': __builtins__,
            'get_global_macro_context': get_global_macro_context, # Make the context getter available
            'quasi_quote_literal': quasi_quote_literal, # Make quasi_quote_literal available in macro execution environment
            'ManipulableASTNodes': ManipulableASTNodes, # Add ManipulableASTNodes for enhanced API
            'enhance': lambda nodes: ManipulableASTNodes(nodes), # Add enhance utility function
            'apply_line_number_preservation': lambda node, info, offset=0: node,  # Placeholder for line preservation
            # Inject ast_template and structure_template so they are available in macro scope
            'ast_template': ast_template,
            'structure_template': structure_template,
        })
        
        # Add user arguments (highest precedence)
        if user_args:
            exec_globals.update(user_args)
            
        # Create and add the macro context
        original_location = SourceLocation(filename=self.filepath, lineno=0, col_offset=0) # Placeholder
        if 'call_node' in user_args: # A special argument that ExpansionTracer should add
            call_node = user_args['call_node']
            original_location = SourceLocation(filename=self.filepath, lineno=call_node.lineno, col_offset=call_node.col_offset)
        
        macro_context = MacroContext(
            original_location=original_location,
            macro_args=user_args,
            source_code=self.source_code
        )
        
        # If macro_def_lineno is provided and the macro context has offset_line_numbers method,
        # set up the line number offset to map to the original macro definition location
        if macro_def_lineno > 0:
            # Use the macro context's offset_line_numbers context manager to set up line number mapping
            macro_context._offset_lines = macro_def_lineno

        # Check if we're in debug mode and need to add debug-specific line offset
        if hasattr(self, 'debug_mode') and self.debug_mode:
            try:
                from .debugging_extension import macro_debugger
                # Set up debug line offset if available
                debug_file = macro_debugger.get_debug_file("current_expansion")  # This will be set during execution
                if debug_file:
                    header_lines = macro_debugger.get_line_offset(debug_file)
                    # We can't set this here since we don't know the function name yet,
                    # but we can prepare for it in the macro context
                    macro_context._debug_header_offset = header_lines
            except Exception:
                pass  # Debug extension not available or not needed
        # Also check for direct AST debug mode
        elif hasattr(self, 'direct_ast_debug') and self.direct_ast_debug:
            # For direct AST debug mode, we want to preserve original line locations
            # This is handled in the visit_Expr method by copying the original node location
            pass

        exec_globals['__macro_context__'] = macro_context

        # Add global symbols from the caller's frame to make functions like try_except_structure available
        # Removed: This mechanism is fragile and introduces unwanted coupling.

        # Explicitly add all registered macros from the registry to make them available
        # print(f"DEBUG: Adding registered macros to exec_globals: {list(TemplateRegistry._templates.keys())}")
        for macro_name, macro_info in self.macro_registry.templates.items():
            if 'func' in macro_info and callable(macro_info['func']):
                exec_globals[macro_name] = macro_info['func'] # Use the original callable function
            elif 'cls' in macro_info and callable(macro_info['cls']):
                exec_globals[macro_name] = macro_info['cls'] # Use the original callable class

        # Inject our custom QUASI_QUOTE_BLOCK into exec_globals.
        # Store reference to exec_globals for placeholder replacement
        self._current_macro_exec_globals = exec_globals
        
        # Inject QUASI_QUOTE_BLOCK and its internal helpers into exec_globals
        exec_globals['QUASI_QUOTE_BLOCK'] = lambda arg_node, _source_line=None: QUASI_QUOTE_BLOCK(arg_node, self.current_macro_accumulator, exec_globals, _source_line=_source_line)
        # Make the accumulator available as 'acc' for use in CAPTURE_CODE transformations
        exec_globals['acc'] = self.current_macro_accumulator
        exec_globals['_pptms_qqb_internal_call'] = _pptms_qqb_internal_call  # Make internal call available
        # Make engine available for decorators
        exec_globals['_handle_function_call_arg'] = _handle_function_call_arg
        exec_globals['_handle_list_arg'] = _handle_list_arg
        exec_globals['_handle_name_arg'] = _handle_name_arg
        exec_globals['_handle_ast_node_arg'] = _handle_ast_node_arg
        
        # Add a special function for automatic emission in accumulator context
        def _auto_emit_structure_template(template_func, *args, **kwargs):
            """Helper function for automatic emission of structure template calls."""
            # Call the template function to get the AST nodes
            result = template_func(*args, **kwargs)
            if isinstance(result, list) and all(isinstance(x, ast.AST) for x in result):
                # Add the result to the accumulator
                self.current_macro_accumulator.extend(result)
                return None  # Don't return anything when emitting
            else:
                # If it's not a list of AST nodes, return as normal
                return result
        
        exec_globals['_auto_emit_structure_template'] = _auto_emit_structure_template
        
        return exec_globals

    def _safe_eval(self, node: ast.AST, globals_dict: Dict[str, Any] = None) -> Any:
        """
        Safely evaluate an AST node with limited capabilities to prevent dangerous operations.
        """
        if globals_dict is None:
            globals_dict = self._current_macro_exec_globals if hasattr(self, '_current_macro_exec_globals') else {}
        
        # Only allow safe operations
        allowed_nodes = (ast.Constant, ast.Name, ast.List, ast.Tuple, ast.Dict, ast.Set, 
                        ast.BinOp, ast.UnaryOp, ast.Compare, ast.BoolOp, ast.IfExp)
        
        if not isinstance(node, allowed_nodes):
            raise ValueError(f"Unsafe AST node type: {type(node).__name__}")
        
        # Ensure the node has lineno information
        if not hasattr(node, 'lineno'):
            node.lineno = 1
            node.col_offset = 0
        
        # Compile and execute in a restricted environment
        try:
            # Fix missing locations if needed
            ast.fix_missing_locations(node)
            code = compile(ast.Expression(body=node), '<macro_eval>', 'eval')
            # Only allow safe built-ins
            safe_builtins = {k: v for k, v in __builtins__.items() 
                           if k in ['len', 'max', 'min', 'sum', 'abs', 'round', 'int', 'float', 'str', 'bool', 'list', 'dict', 'tuple', 'range', 'enumerate', 'zip', 'map', 'filter', 'all', 'any', 'isinstance', 'issubclass', 'hasattr', 'getattr', 'setattr', 'id', 'type', 'sorted', 'reversed']}
            
            return eval(code, {'__builtins__': safe_builtins}, globals_dict)
        except Exception as e:
            raise ValueError(f"Error evaluating AST node: {e}")

    def _find_accumulator_block_body(self, macro_func_def: ast.FunctionDef, macro_name: str) -> List[ast.AST]:
        accumulator_block_body = None
        # DEBUG: Print detailed information about what we're looking for
        # print(f"DEBUG: Searching for AST_ACCUMULATOR_BLOCK in macro '{macro_name}'")
        # print(f"DEBUG: Macro function name: {macro_func_def.name}")
        # print(f"DEBUG: Macro function body length: {len(macro_func_def.body)}")
        for i, node in enumerate(macro_func_def.body):
            # print(f"  Body node {i}: {type(node).__name__} = {ast.dump(node)[:100]}...")
            if isinstance(node, ast.With):
                # print(f"    Found 'with' statement with {len(node.items)} items.")
                for j, item in enumerate(node.items):
                    # print(f"      Item {j}: context_expr = {ast.dump(item.context_expr)}")
                    # Check for direct Name reference (with AST_ACCUMULATOR_BLOCK():)
                    if isinstance(item.context_expr, ast.Name) and item.context_expr.id == 'AST_ACCUMULATOR_BLOCK':
                        # print(f"        *** FOUND AST_ACCUMULATOR_BLOCK (Name)! ***")
                        accumulator_block_body = node.body
                        break
                    # Check for Call reference (with AST_ACCUMULATOR_BLOCK(): - this is what the test actually generates)
                    # The original check was too restrictive; we should be more flexible about args
                    elif isinstance(item.context_expr, ast.Call) and \
                            isinstance(item.context_expr.func, ast.Name) and \
                            item.context_expr.func.id == 'AST_ACCUMULATOR_BLOCK' and \
                            len(item.context_expr.args) == 0:
                        # For AST_ACCUMULATOR_BLOCK, it's usually called with no args: AST_ACCUMULATOR_BLOCK()
                        # But we should be flexible in case there are args
                        # print(f"        *** FOUND AST_ACCUMULATOR_BLOCK (Call)! ***")
                        accumulator_block_body = node.body
                        break
                if accumulator_block_body:
                    break
        
        if not accumulator_block_body:
            # print(f"DEBUG: Could not find AST_ACCUMULATOR_BLOCK in macro '{macro_name}'. Full body was:")
            for i, node in enumerate(macro_func_def.body):
                # print(f"  {i}: {ast.dump(node)}")
                pass # Suppress this print for now
            # Let's also print the actual source if available
            # print(f"DEBUG: Macro function AST dump: {ast.dump(macro_func_def)}")
            raise RuntimeError(f"AST_ACCUMULATOR_BLOCK not found in macro '{macro_name}'")
        return accumulator_block_body
            
    def _process_pre_accumulator_assignments(self, macro_func_def: ast.FunctionDef, accumulator_block_body: List[ast.AST], exec_globals: Dict[str, Any], macro_name: str):
        # Find the actual ast.With node that contains the AST_ACCUMULATOR_BLOCK
        accumulator_with_node = None
        for node in macro_func_def.body:
            if isinstance(node, ast.With):
                for item in node.items:
                    if (isinstance(item.context_expr, ast.Name) and item.context_expr.id == 'AST_ACCUMULATOR_BLOCK') or \
                       (isinstance(item.context_expr, ast.Call) and isinstance(item.context_expr.func, ast.Name) and item.context_expr.func.id == 'AST_ACCUMULATOR_BLOCK'):
                        accumulator_with_node = node
                        break
                if accumulator_with_node:
                    break

        # Collect all statements before the accumulator block
        pre_accumulator_stmts = []
        for node in macro_func_def.body:
            if node is accumulator_with_node:
                break
            pre_accumulator_stmts.append(node)
        
        if pre_accumulator_stmts:
            try:
                # Transform decorators for nested templates to inject source code
                # This is necessary because inspect.getsource fails for dynamically executed code
                class DecoratorTransformer(ast.NodeTransformer):
                    def visit_FunctionDef(self, node):
                        # Check for ast_template or structure_template decorators
                        new_decorators = []
                        template_decorator = None
                        
                        for decorator in node.decorator_list:
                            is_template = False
                            if isinstance(decorator, ast.Name) and decorator.id in ('ast_template', 'structure_template'):
                                is_template = True
                                template_decorator = decorator
                            elif isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Name) and decorator.func.id in ('ast_template', 'structure_template'):
                                is_template = True
                                template_decorator = decorator
                            
                            if not is_template:
                                new_decorators.append(decorator)
                        
                        if template_decorator:
                            # Remove the template decorator from the list
                            node.decorator_list = new_decorators
                            
                            # Get the source code of the function
                            try:
                                source_code = ast.unparse(node)
                            except Exception:
                                # Fallback if unparse fails (shouldn't happen on modern Python)
                                source_code = ""
                            
                            # Create assignment: func._original_source = "..."
                            source_assign = ast.Assign(
                                targets=[ast.Attribute(
                                    value=ast.Name(id=node.name, ctx=ast.Load()),
                                    attr='_original_source',
                                    ctx=ast.Store()
                                )],
                                value=ast.Constant(value=source_code)
                            )
                            ast.copy_location(source_assign, node)
                            
                            # Create assignment: func = decorator(func)
                            decorator_call = ast.Call(
                                func=template_decorator.func if isinstance(template_decorator, ast.Call) else template_decorator,
                                args=[ast.Name(id=node.name, ctx=ast.Load())] + (template_decorator.args if isinstance(template_decorator, ast.Call) else []),
                                keywords=template_decorator.keywords if isinstance(template_decorator, ast.Call) else []
                            )
                            
                            decorate_assign = ast.Assign(
                                targets=[ast.Name(id=node.name, ctx=ast.Store())],
                                value=decorator_call
                            )
                            ast.copy_location(decorate_assign, node)
                            
                            # Return the function def followed by the assignments
                            # We return a list, so we need to be in a context that handles lists (like Module body)
                            # But visit methods usually return a single node or None.
                            # NodeTransformer.visit handles lists if the parent field is a list.
                            return [node, source_assign, decorate_assign]
                        
                        return self.generic_visit(node)

                # Apply the transformation
                transformer = DecoratorTransformer()
                transformed_stmts = []
                for stmt in pre_accumulator_stmts:
                    result = transformer.visit(stmt)
                    if isinstance(result, list):
                        transformed_stmts.extend(result)
                    elif result is not None:
                        transformed_stmts.append(result)
                
                # Compile and execute the pre-accumulator statements
                pre_acc_module = ast.Module(body=transformed_stmts, type_ignores=[])
                ast.fix_missing_locations(pre_acc_module)
                self._sanitize_locations(pre_acc_module)
                
                compiled_pre_acc = compile(pre_acc_module, f'<macro_{macro_name}_pre_acc>', 'exec')
                exec(compiled_pre_acc, exec_globals)
            except Exception as e:
                raise RuntimeError(f"Error executing pre-accumulator logic for '{macro_name}': {e}") from e
        
    def _sanitize_locations(self, node: ast.AST):
        """
        Ensure that all nodes have valid line numbers and end line numbers.
        This fixes issues where end_lineno < lineno, which causes compile() to fail.
        """
        for child in ast.walk(node):
            if hasattr(child, 'lineno') and hasattr(child, 'end_lineno'):
                if child.end_lineno is not None and child.lineno is not None:
                    if child.end_lineno < child.lineno:
                        child.end_lineno = child.lineno
            
            if hasattr(child, 'col_offset') and hasattr(child, 'end_col_offset'):
                if child.end_col_offset is not None and child.col_offset is not None:
                    if child.lineno == child.end_lineno and child.end_col_offset < child.col_offset:
                        child.end_col_offset = child.col_offset
        
    def _execute_accumulator_block(self, accumulator_block_body: List[ast.AST], exec_globals: Dict[str, Any], macro_name: str):
        try:
            if accumulator_block_body:
                accumulator_block_ast = ast.Module(body=accumulator_block_body, type_ignores=[])
                ast.fix_missing_locations(accumulator_block_ast)
                compiled_block = compile(accumulator_block_ast, f'<macro_{macro_name}_accumulator>', 'exec')
                exec(compiled_block, exec_globals)
        except Exception as e:
            raise RuntimeError(f"Error executing macro accumulator block for '{macro_name}': {e}")
            
    def _execute_macro_logic_ast(self, registered_macro_name: str, macro_func: Callable, user_args: Dict[str, Any]) -> List[ast.AST]:
        """
        Executes the macro's Python logic within AST_ACCUMULATOR_BLOCK and collects
        AST nodes from QUASI_QUOTE_BLOCK calls. This is Phase 1 of the PPTMS.
        """
        # If it's a structure template wrapper, call it directly to get the AST nodes
        if getattr(macro_func, '_is_structure_template_wrapper', False):
            expanded_nodes = macro_func(**user_args)
            if isinstance(expanded_nodes, list) and all(isinstance(x, ast.AST) for x in expanded_nodes):
                return expanded_nodes
            else:
                raise ValueError(f"Structure template wrapper '{registered_macro_name}' did not return a list of AST nodes, got {type(expanded_nodes)}")

        # print(f"Executing macro logic for: {macro_func.__name__}")
        
        macro_info = self.macro_registry.get_template(registered_macro_name)
        if macro_info.get('is_class_template'):
            # For class macros, we need the AST of the __call__ method
            if not hasattr(macro_func, '__self__') or not hasattr(macro_func.__self__, '__class__'):
                raise ValueError(f"Class macro function {macro_func.__name__} is not bound to an instance.")
            
            # Get the source of the __call__ method from the class
            # NOTE: inspect.getsource might fail for inherited or dynamically created __call__ methods.
            # A more robust solution might involve requiring explicit source provision or more complex introspection.
            class_obj = macro_func.__self__.__class__
            source_code = inspect.getsource(class_obj.__call__)
            dedented_source_code = textwrap.dedent(source_code)
            func_ast = ast.parse(dedented_source_code)
            
            if not func_ast.body or not isinstance(func_ast.body[0], (ast.FunctionDef, ast.AsyncFunctionDef)):
                raise ValueError(f"Class macro __call__ method for '{registered_macro_name}' must be a function definition.")
            macro_func_def = func_ast.body[0]
            # For class macros, pass the macro_instance (self) to the exec_globals
            # so that self.name and self.value are accessible within the __call__ method.
            user_args['self'] = macro_func.__self__
        else:
            macro_func_def = macro_info['func_ast']
        
        if not macro_func_def:
            raise ValueError(f"Could not find function definition for macro '{macro_func.__name__}' in its AST.")
        
        self.current_macro_accumulator = []
        
        # Get the macro definition line number from the registry
        macro_def_lineno = macro_info.get('absolute_def_lineno', 0)
        
        # Create a copy of the function definition to avoid modifying the registry's cached AST
        # and to adjust line numbers to match the original source file.
        # This ensures that quasi_quote_literal captures AST nodes with correct absolute line numbers.
        macro_func_def = copy.deepcopy(macro_func_def)
        if macro_def_lineno > 1:
            ast.increment_lineno(macro_func_def, macro_def_lineno - 1)
            
        # Inject source line numbers into QUASI_QUOTE_BLOCK calls
        # This enables accurate source mapping for string-based QUASI_QUOTE_BLOCK
        injector = QuasiQuoteBlockLineInjector()
        macro_func_def = injector.visit(macro_func_def)
        
        # Use the accumulated execution environment from expand_macros
        # This ensures state is preserved between macro calls within the same expansion
        exec_globals = self._prepare_execution_environment(macro_func, user_args, macro_def_lineno)

        # Create a temporary module from the macro function's AST to apply transformations
        temp_macro_module_ast = ast.Module(body=[macro_func_def], type_ignores=[])
        ast.fix_missing_locations(temp_macro_module_ast)
        
        # Apply Extension Macro transformations first (higher priority)
        temp_macro_module_ast = self.extension_macro_transformer.transform_macro_ast(temp_macro_module_ast)
        
        # Apply Generic Extension Macro transformations
        temp_macro_module_ast = self.generic_extension_transformer.transform_ast(temp_macro_module_ast)
        
        # Fix missing locations after extension macro transformation
        ast.fix_missing_locations(temp_macro_module_ast)
        
        # Apply Meta-macro transformations (e.g., auto_transform)
        # Pass macro_info so meta-macros can check auto_transform flag
        # Apply Meta-macro transformations (e.g., auto_transform)
        # Pass macro_info so meta-macros can check auto_transform flag
        macro_info = self.macro_registry.get_template(registered_macro_name) # Get macro_info here
        
        # Add the current macro registry to macro_info for meta-macros to use
        macro_info['_current_registry'] = self.macro_registry # NEW LINE
        
        temp_macro_module_ast = self.meta_macro_transformer.transform_macro_ast(
            temp_macro_module_ast,
            macro_metadata=macro_info
        ) # NEW BLOCK
        
        # Apply MacroExpander's own visit method to transform the macro's AST
        # This will handle quasi_quote_literal and replace it with an assignment
        transformed_macro_module_ast = self.visit(temp_macro_module_ast)
        
        # Extract the transformed macro function definition
        if not transformed_macro_module_ast.body or not isinstance(transformed_macro_module_ast.body[0], (ast.FunctionDef, ast.AsyncFunctionDef)):
            raise RuntimeError(f"Macro '{macro_func.__name__}' transformation resulted in an invalid AST.")
        transformed_macro_func_def = transformed_macro_module_ast.body[0]
        
        accumulator_block_body = self._find_accumulator_block_body(transformed_macro_func_def, macro_func.__name__)
        
        self._process_pre_accumulator_assignments(transformed_macro_func_def, accumulator_block_body, exec_globals, macro_func.__name__)
        
        self._execute_accumulator_block(accumulator_block_body, exec_globals, macro_func.__name__)
        
        accumulated_nodes = list(self.current_macro_accumulator)
        # print(f"Accumulated {len(accumulated_nodes)} nodes for {macro_func.__name__}")
        
        return accumulated_nodes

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

    def _resolve_macro_name(self, macro_name: str) -> str:
        """Helper to resolve the full module path for a macro name."""
        full_macro_name = None
        
        # Use effective contexts if they were passed to expand_macros
        effective_local_context = getattr(self, '_effective_local_context', self.local_context)
        effective_global_context = getattr(self, '_effective_global_context', self.global_context)
        
        if macro_name in effective_local_context:
            if hasattr(effective_local_context[macro_name], '__module__'):
                full_macro_name = f"{effective_local_context[macro_name].__module__}.{macro_name}"
            else:
                full_macro_name = macro_name
        elif macro_name in effective_global_context:
            if hasattr(effective_global_context[macro_name], '__module__'):
                full_macro_name = f"{effective_global_context[macro_name].__module__}.{macro_name}"
            else:
                full_macro_name = macro_name
        else:
            full_macro_name = macro_name
            
        # Check if the full name exists in the current registry
        if full_macro_name in self.macro_registry.templates:
            return full_macro_name
            
        # Check if the simple name exists in the current registry
        if macro_name in self.macro_registry.templates:
            return macro_name
            
        # If not found in current registry, return the full name (will cause proper error)
        return full_macro_name

    def _extract_call_arguments(self, call_node: ast.Call) -> Tuple[List[Any], Dict[str, Any]]:
        """
        Helper to extract arguments from an ast.Call node.
        For macro expansion, these arguments are now expected to be AST nodes,
        not evaluated Python values.
        """
        args = []
        kwargs = {}
        for arg_node in call_node.args:
            args.append(arg_node) # Append AST node directly
        for kw in call_node.keywords:
            kwargs[kw.arg] = kw.value # Append AST node directly
        return args, kwargs

    def visit_Module(self, node: ast.Module) -> ast.Module:
        # Check if this is the top-level module visit
        is_top_level = not self._in_top_level_module
        if is_top_level:
            self._in_top_level_module = True
        
        new_body = []
        for i, stmt in enumerate(node.body):
            # Store the original line number of the statement before visiting
            # original_stmt_lineno = stmt.lineno # Not directly used for source map in this heuristic

            transformed_stmt = self.visit(stmt)

            if isinstance(transformed_stmt, list):
                new_body.extend(transformed_stmt)
                # current_generated_lineno is updated in visit_Expr for macro expansions
                # For non-macro statements that become a list, we'll assume each adds a line.
                # This is a very rough heuristic.
                # self.current_generated_lineno += len(transformed_stmt) # This is handled by visit_Expr for macros
            elif transformed_stmt is not None:
                new_body.append(transformed_stmt)
                # If a single statement was returned and it wasn't a macro,
                # we assume it adds one line to the generated code.
                # This is a heuristic.
                # Only increment if it's not a macro call that was already handled by visit_Expr
                # AND we're in the top-level module
                if is_top_level and not (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call) and
                        isinstance(stmt.value.func, ast.Name) and\
                        self._resolve_macro_name(stmt.value.func.id) in self.macro_registry.templates):
                    self.current_generated_lineno += 1
            # If transformed_stmt is None, the statement was removed, so no line increment.

        if is_top_level:
            self._in_top_level_module = False
        
        node.body = new_body
        return node

    def visit_Expr(self, node: ast.Expr) -> Union[ast.Expr, List[ast.AST]]:
        # First, visit the children to ensure any nested macros are expanded
        self.generic_visit(node)

        # Check if the expression's value is a Call node
        if isinstance(node.value, ast.Call):
            call_node = node.value
            # Handle both Name and Attribute function calls
            if isinstance(call_node.func, ast.Name):
                macro_name = call_node.func.id
                full_macro_name = self._resolve_macro_name(macro_name)
            elif isinstance(call_node.func, ast.Attribute):
                # For Attribute calls like module.function, we need to extract the function name
                # We'll try to resolve the full path and see if it matches a registered macro
                macro_name = call_node.func.attr
                full_macro_name = self._resolve_macro_name(macro_name)
                
                # Also check if the full qualified name matches a registered macro
                def _get_full_attribute_name(attr_node):
                    """Recursively get the full attribute name like 'a.b.c'"""
                    if isinstance(attr_node, ast.Name):
                        return attr_node.id
                    elif isinstance(attr_node, ast.Attribute):
                        value_name = _get_full_attribute_name(attr_node.value)
                        if value_name is None:
                            return None
                        return value_name + '.' + attr_node.attr
                    else:
                        return None
                        
                full_qualified_name = _get_full_attribute_name(call_node.func)
                if full_qualified_name and full_qualified_name in self.macro_registry.templates:
                    full_macro_name = full_qualified_name
            else:
                # Not a macro call
                return node

            if full_macro_name in self.macro_registry.templates:
                    macro_info = self.macro_registry.get_template(full_macro_name)

                    if macro_info.get('is_class_template'):
                        macro_cls = macro_info['cls']
                        args, kwargs = self._extract_call_arguments(call_node)

                        try:
                            # For class macros, arguments are still evaluated Python values
                            # when instantiating the class.
                            evaluated_args = [_evaluate_ast_node(arg, self.global_context) for arg in args]
                            evaluated_kwargs = {k: _evaluate_ast_node(v, self.global_context) for k, v in kwargs.items()}
                            macro_instance = macro_cls(*evaluated_args, **evaluated_kwargs)
                        except Exception as e:
                            raise RuntimeError(f"Error instantiating class macro \"{full_macro_name}\": {e}")

                        if not hasattr(macro_instance, '__call__') or not callable(macro_instance.__call__):
                            raise TypeError(f"Class macro \"{full_macro_name}\" must have a __call__ method.")

                        # Create and populate a MacroExpansion object for class macros
                        original_location = SourceLocation(filename=self.filepath, lineno=node.lineno, col_offset=node.col_offset)
                        macro_expansion = MacroExpansion(
                            macro_name=full_macro_name,
                            original_location=original_location,
                            template_args={}
                        )
                        self.debug_info.macro_expansions.append(macro_expansion)

                        # Create user_args with call_node so that _prepare_execution_environment can access it
                        user_args_with_call_node = {'call_node': node}

                        expanded_nodes = self._execute_macro_logic_ast(full_macro_name, macro_instance.__call__, user_args_with_call_node) # Pass user_args with call_node

                        # Update the MacroExpansion with the expanded nodes
                        macro_expansion.expanded_nodes = expanded_nodes

                        # Fix locations for the new nodes and set them to the original macro call's location
                        for n in expanded_nodes:
                            # Check if the macro context has line number preservation settings
                            if hasattr(self, '_current_macro_exec_globals') and '__macro_context__' in self._current_macro_exec_globals:
                                macro_context = self._current_macro_exec_globals['__macro_context__']
                                if hasattr(macro_context, '_preserve_lines') and macro_context._preserve_lines:
                                    # If preserve_lines is True, do not override the original location
                                    # The nodes should keep their original locations as much as possible
                                    ast.fix_missing_locations(n)
                                elif hasattr(macro_context, '_offset_lines') and macro_context._offset_lines is not None:
                                    # If offset_lines is set, adjust the line numbers relative to the offset
                                    original_lineno = n.lineno if hasattr(n, 'lineno') else node.lineno
                                    n.lineno = macro_context.map_line(original_lineno)
                                    ast.fix_missing_locations(n)
                                elif hasattr(self, 'direct_ast_debug') and self.direct_ast_debug:
                                    # In direct AST debug mode, map to where the macro was defined
                                    # This ensures that when stepping into generated functions,
                                    # the debugger maps back to the macro definition location
                                    
                                    # Get macro definition location from registry
                                    macro_info = self.macro_registry.get_template(full_macro_name)
                                    def_lineno = macro_info.get('absolute_def_lineno', n.lineno if hasattr(n, 'lineno') else 1)
                                    def_filename = macro_info.get('absolute_def_filename', self.filepath)
                                    
                                    # For function definitions, we might want to map to the template code location
                                    # instead of just the macro definition, especially if the template has its own logic
                                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                                        # For function definitions, find the first executable statement in the function body
                                        # This is likely where the user wants to debug (the template logic)
                                        first_stmt_line = n.lineno  # Default to function definition line
                                        
                                        # Look for the first statement in the function body that has a line number
                                        for stmt in n.body:
                                            if hasattr(stmt, 'lineno') and stmt.lineno > 0:
                                                first_stmt_line = stmt.lineno
                                                break
                                        
                                        # For function definitions, map to absolute position by adding macro definition line
                                        # and the relative line number from quasi_quote_literal capture
                                        # n.lineno is the relative line number from quasi_quote_literal context
                                        quasi_literal_offset = n.lineno  # The relative line number from quasi_quote_literal
                                        target_line = def_lineno + quasi_literal_offset - 1  # -1 for 0-based offset calculation
                                        
                                        print(f"DEBUG: Mapping function '{n.name}' from quasi_quote_literal line {n.lineno} to absolute line")
                                        print(f"DEBUG: Macro definition at line {def_lineno}, quasi_literal offset: {quasi_literal_offset}")
                                        print(f"DEBUG: Calculated target line: {target_line}")
                                        print(f"DEBUG: Macro info: absolute_def_lineno={macro_info.get('absolute_def_lineno')}, absolute_def_filename={macro_info.get('absolute_def_filename')}")
                                        
                                        # Apply line number adjustment carefully to avoid invalid ranges
                                        if target_line > 0 and hasattr(n, 'lineno'):
                                            # Calculate offset to move the main node to the target line
                                            original_main_lineno = n.lineno
                                            offset = target_line - original_main_lineno
                                            
                                            # Apply the offset to all nodes in the tree, making sure to preserve valid ranges
                                            for node_to_adjust in ast.walk(n):
                                                if hasattr(node_to_adjust, 'lineno') and node_to_adjust.lineno > 0:
                                                    original_lineno = node_to_adjust.lineno
                                                    node_to_adjust.lineno = max(1, original_lineno + offset)
                                                    
                                                    # Handle end_lineno if it exists
                                                    if hasattr(node_to_adjust, 'end_lineno') and node_to_adjust.end_lineno is not None:
                                                        original_end_lineno = node_to_adjust.end_lineno
                                                        node_to_adjust.end_lineno = max(node_to_adjust.lineno, original_end_lineno + offset)
                                            
                                            ast.fix_missing_locations(n)
                                        else:
                                            # Fallback to original behavior
                                            ast.copy_location(n, node)
                                            ast.fix_missing_locations(n)
                                    else:
                                        # For non-function nodes, use the original approach
                                        # Apply line number adjustment carefully to avoid invalid ranges
                                        if def_lineno > 0 and hasattr(n, 'lineno'):
                                            # Calculate offset to move the main node to the definition line
                                            original_main_lineno = n.lineno
                                            offset = def_lineno - original_main_lineno
                                            
                                            # Apply the offset to all nodes in the tree, making sure to preserve valid ranges
                                            for node_to_adjust in ast.walk(n):
                                                if hasattr(node_to_adjust, 'lineno') and node_to_adjust.lineno > 0:
                                                    original_lineno = node_to_adjust.lineno
                                                    node_to_adjust.lineno = max(1, original_lineno + offset)
                                                    
                                                    # Handle end_lineno if it exists
                                                    if hasattr(node_to_adjust, 'end_lineno') and node_to_adjust.end_lineno is not None:
                                                        original_end_lineno = node_to_adjust.end_lineno
                                                        node_to_adjust.end_lineno = max(node_to_adjust.lineno, original_end_lineno + offset)
                                            
                                            ast.fix_missing_locations(n)
                                        else:
                                            # Fallback to original behavior
                                            ast.copy_location(n, node)
                                            ast.fix_missing_locations(n)
                                elif hasattr(self, 'debug_mode') and self.debug_mode and hasattr(self, '_debug_info'):
                                    # In file-based debug mode, apply header line offset
                                    header_offset = self._debug_info.get('header_lines', 0)
                                    original_lineno = n.lineno if hasattr(n, 'lineno') else -1
                                    if hasattr(n, 'lineno'):
                                        n.lineno = n.lineno + header_offset
                                    # Also apply the same offset to all child nodes
                                    for child_node in ast.walk(n):
                                        if hasattr(child_node, 'lineno') and child_node != n:
                                            original_child_lineno = child_node.lineno
                                            child_node.lineno = child_node.lineno + header_offset
                                    ast.fix_missing_locations(n)
                                    
                                    # Debug print to show line number changes
                                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                                        print(f"DEBUG: Function '{n.name}' line changed from {original_lineno} to {n.lineno} (header offset: +{header_offset})")
                                        for child_node in ast.walk(n):
                                            if hasattr(child_node, 'lineno') and child_node != n:
                                                if isinstance(child_node, (ast.Assign, ast.Return, ast.If, ast.Expr)):
                                                    print(f"DEBUG: {type(child_node).__name__} line changed to {child_node.lineno}")
                                else:
                                    # Default behavior: copy location from the original macro call
                                    ast.copy_location(n, node) # Copy lineno and col_offset from the original macro call
                                    ast.fix_missing_locations(n)
                            else:
                                # Default behavior: copy location from the original macro call
                                ast.copy_location(n, node) # Copy lineno and col_offset from the original macro call
                                ast.fix_missing_locations(n) # Ensure all nested nodes have locations
                            
                            # Attach a SourceReference to the node after setting its location
                            if hasattr(n, 'lineno') and hasattr(n, 'col_offset'):
                                end_lineno = n.end_lineno if hasattr(n, 'end_lineno') else n.lineno
                                end_col_offset = n.end_col_offset if hasattr(n, 'end_col_offset') else n.col_offset + 1
                                
                                # Get the original source text for this node if possible
                                original_text = ""
                                if self.source_code:
                                    source_lines = self.source_code.splitlines()
                                    if 1 <= n.lineno <= len(source_lines):
                                        line = source_lines[n.lineno - 1]
                                        # For simplicity, we'll use the whole line as the original text
                                        # A more sophisticated implementation could extract the exact text
                                        original_text = line
                                
                                setattr(n, '_source_ref', SourceReference(
                                    filename=self.filepath,
                                    lineno=n.lineno,
                                    col_offset=n.col_offset,
                                    end_lineno=end_lineno,
                                    end_col_offset=end_col_offset,
                                    original_text=original_text,
                                    macro_name=full_macro_name
                                ))

                        # --- New for Source Map (similar to class macros) ---
                        if expanded_nodes:
                            self._record_source_map_for_expansion(expanded_nodes, full_macro_name, node.lineno)
                        # --- End New for Source Map ---

                        # Replace the Expr statement with the list of expanded statements
                        return expanded_nodes
                    else: # This is the new block for function macros
                        macro_func = macro_info['func']
                        
                        # Extract arguments as AST nodes directly
                        call_args, call_kwargs = self._extract_call_arguments(call_node)

                        # Map AST arguments to macro function parameter names and evaluate them
                        macro_func_args_for_exec = {}
                        macro_signature = inspect.signature(macro_func)
                        param_names = list(macro_signature.parameters.keys())

                        # Prepare execution globals for evaluating arguments
                        exec_globals_for_args = self._prepare_execution_environment(macro_func, {})
                        
                        for i, param_name in enumerate(param_names):
                            if i < len(call_args):
                                # Evaluate the AST node to get the actual value
                                try:
                                    evaluated_arg = _evaluate_ast_node(call_args[i], exec_globals_for_args)
                                    macro_func_args_for_exec[param_name] = evaluated_arg
                                except Exception as e:
                                    # If evaluation fails, pass the AST node as is
                                    macro_func_args_for_exec[param_name] = call_args[i]
                            elif param_name in call_kwargs:
                                # Evaluate the AST node to get the actual value
                                try:
                                    evaluated_kwarg = _evaluate_ast_node(call_kwargs[param_name], exec_globals_for_args)
                                    macro_func_args_for_exec[param_name] = evaluated_kwarg
                                except Exception as e:
                                    # If evaluation fails, pass the AST node as is
                                    macro_func_args_for_exec[param_name] = call_kwargs[param_name]
                            # Default values are handled by the macro's own AST execution if present

                        # Create and populate a MacroExpansion object for function macros
                        original_location = SourceLocation(filename=self.filepath, lineno=node.lineno, col_offset=node.col_offset)
                        macro_expansion = MacroExpansion(
                            macro_name=full_macro_name,
                            original_location=original_location,
                            template_args=macro_func_args_for_exec
                        )
                        self.debug_info.macro_expansions.append(macro_expansion)

                        # Add the call_node to the macro_func_args_for_exec so that _prepare_execution_environment can access it
                        macro_func_args_for_exec['call_node'] = node

                        # Execute the macro's Python logic to get the expanded AST nodes
                        expanded_nodes = self._execute_macro_logic_ast(full_macro_name, macro_func, macro_func_args_for_exec)

                        # Update the MacroExpansion with the expanded nodes
                        macro_expansion.expanded_nodes = expanded_nodes

                        # Fix locations for the new nodes and set them to the original macro call's location
                        for n in expanded_nodes:
                            # Check if the macro context has line number preservation settings
                            macro_context = None
                            if hasattr(self, '_current_macro_exec_globals') and '__macro_context__' in self._current_macro_exec_globals:
                                macro_context = self._current_macro_exec_globals['__macro_context__']
                                if hasattr(macro_context, '_preserve_lines') and macro_context._preserve_lines:
                                    # If preserve_lines is True, do not override the original location
                                    # The nodes should keep their original locations as much as possible
                                    ast.fix_missing_locations(n)
                                elif hasattr(self, 'direct_ast_debug') and self.direct_ast_debug:
                                    # In direct AST debug mode, map to where the macro was defined
                                    # This ensures that when stepping into generated functions,
                                    # the debugger maps back to the macro definition location
                                    
                                    # Get macro definition location from registry
                                    macro_info = self.macro_registry.get_template(full_macro_name)
                                    def_lineno = macro_info.get('absolute_def_lineno', n.lineno if hasattr(n, 'lineno') else 1)
                                    def_filename = macro_info.get('absolute_def_filename', self.filepath)
                                    
                                    # For function definitions, we might want to map to the template code location
                                    # instead of just the macro definition, especially if the template has its own logic
                                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                                        # For function definitions, find the first executable statement in the function body
                                        # This is likely where the user wants to debug (the template logic)
                                        first_stmt_line = n.lineno  # Default to function definition line
                                        
                                        # Look for the first statement in the function body that has a line number
                                        for stmt in n.body:
                                            if hasattr(stmt, 'lineno') and stmt.lineno > 0:
                                                first_stmt_line = stmt.lineno
                                                break
                                        
                                        # For function definitions, map to absolute position by adding macro definition line
                                        # and the relative line number from quasi_quote_literal capture
                                        # n.lineno is the relative line number from quasi_quote_literal context
                                        quasi_literal_offset = n.lineno  # The relative line number from quasi_quote_literal
                                        target_line = def_lineno + quasi_literal_offset - 1  # -1 for 0-based offset calculation
                                        
                                        print(f"DEBUG: Mapping function '{n.name}' from quasi_quote_literal line {n.lineno} to absolute line")
                                        print(f"DEBUG: Macro definition at line {def_lineno}, quasi_literal offset: {quasi_literal_offset}")
                                        print(f"DEBUG: Calculated target line: {target_line}")
                                        print(f"DEBUG: Macro info: absolute_def_lineno={macro_info.get('absolute_def_lineno')}, absolute_def_filename={macro_info.get('absolute_def_filename')}")
                                        
                                        # Apply line number adjustment carefully to avoid invalid ranges
                                        if target_line > 0 and hasattr(n, 'lineno'):
                                            # Calculate offset to move the main node to the target line
                                            original_main_lineno = n.lineno
                                            offset = target_line - original_main_lineno
                                            
                                            # Apply the offset to all nodes in the tree, making sure to preserve valid ranges
                                            for node_to_adjust in ast.walk(n):
                                                if hasattr(node_to_adjust, 'lineno') and node_to_adjust.lineno > 0:
                                                    original_lineno = node_to_adjust.lineno
                                                    node_to_adjust.lineno = max(1, original_lineno + offset)
                                                    
                                                    # Handle end_lineno if it exists
                                                    if hasattr(node_to_adjust, 'end_lineno') and node_to_adjust.end_lineno is not None:
                                                        original_end_lineno = node_to_adjust.end_lineno
                                                        node_to_adjust.end_lineno = max(node_to_adjust.lineno, original_end_lineno + offset)
                                            
                                            ast.fix_missing_locations(n)
                                        else:
                                            # Fallback to original behavior
                                            ast.copy_location(n, node)
                                            ast.fix_missing_locations(n)
                                    else:
                                        # For non-function nodes, use the original approach
                                        # Apply line number adjustment carefully to avoid invalid ranges
                                        if def_lineno > 0 and hasattr(n, 'lineno'):
                                            # Calculate offset to move the main node to the definition line
                                            original_main_lineno = n.lineno
                                            offset = def_lineno - original_main_lineno
                                            
                                            # Apply the offset to all nodes in the tree, making sure to preserve valid ranges
                                            for node_to_adjust in ast.walk(n):
                                                if hasattr(node_to_adjust, 'lineno') and node_to_adjust.lineno > 0:
                                                    original_lineno = node_to_adjust.lineno
                                                    node_to_adjust.lineno = max(1, original_lineno + offset)
                                                    
                                                    # Handle end_lineno if it exists
                                                    if hasattr(node_to_adjust, 'end_lineno') and node_to_adjust.end_lineno is not None:
                                                        original_end_lineno = node_to_adjust.end_lineno
                                                        node_to_adjust.end_lineno = max(node_to_adjust.lineno, original_end_lineno + offset)
                                            
                                            ast.fix_missing_locations(n)
                                        else:
                                            # Fallback to original behavior
                                            ast.copy_location(n, node)
                                            ast.fix_missing_locations(n)
                                elif hasattr(macro_context, '_offset_lines') and macro_context._offset_lines is not None:
                                    # If offset_lines is set, adjust the line numbers relative to the offset
                                    original_lineno = n.lineno if hasattr(n, 'lineno') else node.lineno
                                    n.lineno = macro_context.map_line(original_lineno)
                                    ast.fix_missing_locations(n)
                                elif hasattr(self, 'debug_mode') and self.debug_mode and hasattr(self, '_debug_info'):
                                    # In file-based debug mode, apply header line offset
                                    header_offset = self._debug_info.get('header_lines', 0)
                                    if hasattr(n, 'lineno'):
                                        n.lineno = n.lineno + header_offset
                                    # Also apply the same offset to all child nodes
                                    for child_node in ast.walk(n):
                                        if hasattr(child_node, 'lineno') and child_node != n:
                                            child_node.lineno = child_node.lineno + header_offset
                                    ast.fix_missing_locations(n)
                                else:
                                    # Default behavior: copy location from the original macro call
                                    ast.copy_location(n, node) # Copy lineno and col_offset from the original macro call
                                    ast.fix_missing_locations(n)
                            else:
                                # Default behavior: copy location from the original macro call
                                ast.copy_location(n, node) # Copy lineno and col_offset from the original macro call
                                ast.fix_missing_locations(n)
                            
                            # Attach a SourceReference to the node after setting its location
                            if hasattr(n, 'lineno') and hasattr(n, 'col_offset'):
                                end_lineno = n.end_lineno if hasattr(n, 'end_lineno') else n.lineno
                                end_col_offset = n.end_col_offset if hasattr(n, 'end_col_offset') else n.col_offset + 1
                                
                                # Get the original source text for this node if possible
                                original_text = ""
                                if self.source_code:
                                    source_lines = self.source_code.splitlines()
                                    if 1 <= n.lineno <= len(source_lines):
                                        line = source_lines[n.lineno - 1]
                                        # For simplicity, we'll use the whole line as the original text
                                        # A more sophisticated implementation could extract the exact text
                                        original_text = line
                                
                                # Use the macro context to create the source reference if available
                                if macro_context:
                                    source_ref = macro_context.create_source_reference(n, full_macro_name)
                                    setattr(n, '_source_ref', source_ref)
                                else:
                                    setattr(n, '_source_ref', SourceReference(
                                        filename=self.filepath,
                                        lineno=n.lineno,
                                        col_offset=n.col_offset,
                                        end_lineno=end_lineno,
                                        end_col_offset=end_col_offset,
                                        original_text=original_text,
                                        macro_name=full_macro_name
                                    ))

                        # --- New for Source Map ---
                        if expanded_nodes:
                            self._record_source_map_for_expansion(expanded_nodes, full_macro_name, node.lineno)
                        # --- End New for Source Map ---

                        # Replace the Expr statement with the list of expanded statements
                        return expanded_nodes

        # If not a macro call, return the node as-is
        return self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> Union[ast.FunctionDef, List[ast.AST]]:
        # Process decorators that might be macro calls
        current_node = node
        processed_any = True
        
        # Keep processing until no more macro decorators are found
        while processed_any:
            processed_any = False
            # Check if current_node is a list (result of transformation) and handle appropriately
            if isinstance(current_node, list):
                # If it's a list, we can't process decorators on it, so return it directly
                return current_node
            
            # Process decorators in reverse order (as they are applied)
            for i, decorator in enumerate(reversed(current_node.decorator_list)):
                # Check if this decorator is a macro call
                if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Name):
                    macro_name = decorator.func.id
                    full_macro_name = self._resolve_macro_name(macro_name)
                    
                    # Check if this is a registered macro template
                    if full_macro_name in self.macro_registry.templates:
                        # This is a macro decorator - expand it with the function as context
                        # Remove this decorator from the function before passing it to the macro
                        modified_func = ast.FunctionDef(
                            name=current_node.name,
                            args=current_node.args,
                            body=current_node.body,
                            decorator_list=[d for j, d in enumerate(current_node.decorator_list) if j != len(current_node.decorator_list) - 1 - i],
                            returns=current_node.returns,
                            lineno=current_node.lineno,
                            col_offset=current_node.col_offset
                        )
                        ast.copy_location(modified_func, current_node)
                        ast.fix_missing_locations(modified_func)
                        result = self._expand_decorator_macro(modified_func, decorator, full_macro_name)
                        current_node = result
                        processed_any = True
                        break  # Break to reprocess the new node/decorators
                elif isinstance(decorator, ast.Name):
                    # Check for simple macro decorator (without arguments)
                    macro_name = decorator.id
                    full_macro_name = self._resolve_macro_name(macro_name)
                    
                    if full_macro_name in self.macro_registry.templates:
                        # This is a simple macro decorator - expand it with the function as context
                        # Create a dummy Call node for consistency
                        dummy_call = ast.Call(func=decorator, args=[], keywords=[])
                        # Copy location info from the decorator to the dummy call
                        ast.copy_location(dummy_call, decorator)
                        # Remove this decorator from the function before passing it to the macro
                        modified_func = ast.FunctionDef(
                            name=current_node.name,
                            args=current_node.args,
                            body=current_node.body,
                            decorator_list=[d for j, d in enumerate(current_node.decorator_list) if j != len(current_node.decorator_list) - 1 - i],
                            returns=current_node.returns,
                            lineno=current_node.lineno,
                            col_offset=current_node.col_offset
                        )
                        ast.copy_location(modified_func, current_node)
                        ast.fix_missing_locations(modified_func)
                        result = self._expand_decorator_macro(modified_func, dummy_call, full_macro_name)
                        current_node = result
                        processed_any = True
                        break  # Break to reprocess the new node/decorators
        
        # Visit the function body to process nested nodes, but only if current_node is not a list
        if not isinstance(current_node, list):
            self.generic_visit(current_node)
        
        return current_node

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> Union[ast.AsyncFunctionDef, List[ast.AST]]:
        # Process decorators that might be macro calls - same logic as visit_FunctionDef
        current_node = node
        processed_any = True
        
        # Keep processing until no more macro decorators are found
        while processed_any:
            processed_any = False
            # Check if current_node is a list (result of transformation) and handle appropriately
            if isinstance(current_node, list):
                # If it's a list, we can't process decorators on it, so return it directly
                return current_node
            
            # Process decorators in reverse order (as they are applied)
            for i, decorator in enumerate(reversed(current_node.decorator_list)):
                # Check if this decorator is a macro call
                if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Name):
                    macro_name = decorator.func.id
                    full_macro_name = self._resolve_macro_name(macro_name)
                    
                    # Check if this is a registered macro template
                    if full_macro_name in self.macro_registry.templates:
                        # This is a macro decorator - expand it with the function as context
                        # Remove this decorator from the function before passing it to the macro
                        modified_func = ast.AsyncFunctionDef(
                            name=current_node.name,
                            args=current_node.args,
                            body=current_node.body,
                            decorator_list=[d for j, d in enumerate(current_node.decorator_list) if j != len(current_node.decorator_list) - 1 - i],
                            returns=current_node.returns,
                            lineno=current_node.lineno,
                            col_offset=current_node.col_offset
                        )
                        ast.copy_location(modified_func, current_node)
                        ast.fix_missing_locations(modified_func)
                        result = self._expand_decorator_macro(modified_func, decorator, full_macro_name)
                        current_node = result
                        processed_any = True
                        break  # Break to reprocess the new node/decorators
                elif isinstance(decorator, ast.Name):
                    # Check for simple macro decorator (without arguments)
                    macro_name = decorator.id
                    full_macro_name = self._resolve_macro_name(macro_name)
                    
                    if full_macro_name in self.macro_registry.templates:
                        # This is a simple macro decorator - expand it with the function as context
                        # Create a dummy Call node for consistency
                        dummy_call = ast.Call(func=decorator, args=[], keywords=[])
                        # Copy location info from the decorator to the dummy call
                        ast.copy_location(dummy_call, decorator)
                        # Remove this decorator from the function before passing it to the macro
                        modified_func = ast.AsyncFunctionDef(
                            name=current_node.name,
                            args=current_node.args,
                            body=current_node.body,
                            decorator_list=[d for j, d in enumerate(current_node.decorator_list) if j != len(current_node.decorator_list) - 1 - i],
                            returns=current_node.returns,
                            lineno=current_node.lineno,
                            col_offset=current_node.col_offset
                        )
                        ast.copy_location(modified_func, current_node)
                        ast.fix_missing_locations(modified_func)
                        result = self._expand_decorator_macro(modified_func, dummy_call, full_macro_name)
                        current_node = result
                        processed_any = True
                        break  # Break to reprocess the new node/decorators
        
        # Visit the function body to process nested nodes, but only if current_node is not a list
        if not isinstance(current_node, list):
            self.generic_visit(current_node)
        
        return current_node

    def _expand_decorator_macro(self, func_node: ast.FunctionDef, decorator_call: ast.Call, macro_name: str) -> Union[ast.FunctionDef, List[ast.AST]]:
        """
        Expand a macro decorator with the decorated function as context.
        
        Args:
            func_node: The decorated function AST node
            decorator_call: The decorator call AST node
            macro_name: The full name of the macro template
        
        Returns:
            The expanded AST nodes
        """
        # Get the macro template
        macro_info = self.macro_registry.get_template(macro_name)
        
        if macro_info.get('is_class_template'):
            # Handle class templates
            macro_cls = macro_info['cls']
            args, kwargs = self._extract_call_arguments(decorator_call)
            
            try:
                # For class macros, arguments are still evaluated Python values
                # when instantiating the class.
                evaluated_args = [_evaluate_ast_node(arg, self.global_context) for arg in args]
                evaluated_kwargs = {k: _evaluate_ast_node(v, self.global_context) for k, v in kwargs.items()}
                macro_instance = macro_cls(*evaluated_args, **evaluated_kwargs)
            except Exception as e:
                raise RuntimeError(f"Error instantiating class macro '{macro_name}': {e}")

            if not hasattr(macro_instance, '__call__') or not callable(macro_instance.__call__):
                raise TypeError(f"Class macro '{macro_name}' must have a __call__ method.")

            # Pass the function as a special argument to the macro
            user_args = {'__decorated_function__': func_node, 'call_node': decorator_call}
            
            # Create and populate a MacroExpansion object for class decorator macros
            original_location = SourceLocation(filename=self.filepath, lineno=decorator_call.lineno, col_offset=decorator_call.col_offset)
            macro_expansion = MacroExpansion(
                macro_name=macro_name,
                original_location=original_location,
                template_args=user_args
            )
            self.debug_info.macro_expansions.append(macro_expansion)

            expanded_nodes = self._execute_macro_logic_ast(macro_name, macro_instance.__call__, user_args)

            # Update the MacroExpansion with the expanded nodes
            macro_expansion.expanded_nodes = expanded_nodes

            # Fix locations for the new nodes and set them to the original function's location
            for n in expanded_nodes:
                ast.copy_location(n, func_node)
                ast.fix_missing_locations(n)
                
                # Attach a SourceReference to the node after setting its location
                if hasattr(n, 'lineno') and hasattr(n, 'col_offset'):
                    end_lineno = n.end_lineno if hasattr(n, 'end_lineno') else n.lineno
                    end_col_offset = n.end_col_offset if hasattr(n, 'end_col_offset') else n.col_offset + 1
                    
                    # Use the macro context to create the source reference if available
                    macro_context = None
                    if hasattr(self, '_current_macro_exec_globals') and '__macro_context__' in self._current_macro_exec_globals:
                        macro_context = self._current_macro_exec_globals['__macro_context__']
                    
                    # For decorator macros, the reference should point to the decorator line, not the function line
                    decorator_lineno = decorator_call.lineno if hasattr(decorator_call, 'lineno') else func_node.lineno
                    
                    # Get the original source text for the decorator line if possible
                    # For decorator macros, we want the text from the decorator line, not the function line
                    original_text = ""
                    if self.source_code:
                        source_lines = self.source_code.splitlines()
                        if 1 <= decorator_lineno <= len(source_lines):
                            line = source_lines[decorator_lineno - 1]
                            # For simplicity, we'll use the whole line as the original text
                            # A more sophisticated implementation could extract the exact text
                            original_text = line
                    
                    if macro_context:
                        # Create a source reference pointing to the decorator location
                        source_ref = SourceReference(
                            filename=self.filepath,
                            lineno=decorator_lineno,
                            col_offset=decorator_call.col_offset if hasattr(decorator_call, 'col_offset') else 0,
                            end_lineno=end_lineno,
                            end_col_offset=end_col_offset,
                            original_text=original_text,
                            macro_name=macro_name
                        )
                        setattr(n, '_source_ref', source_ref)
                    else:
                        setattr(n, '_source_ref', SourceReference(
                            filename=self.filepath,
                            lineno=decorator_lineno,
                            col_offset=decorator_call.col_offset if hasattr(decorator_call, 'col_offset') else 0,
                            end_lineno=end_lineno,
                            end_col_offset=end_col_offset,
                            original_text=original_text,
                            macro_name=macro_name
                        ))

            # Update source map
            if expanded_nodes:
                # Check if the nodes have template source line metadata
                template_line = func_node.lineno  # Default to function definition line
                if expanded_nodes and hasattr(expanded_nodes[0], '_template_source_line'):
                    template_line = expanded_nodes[0]._template_source_line
                
                start_line = self.current_generated_lineno
                self.macro_call_locations.append((
                    start_line,
                    self.filepath,
                    template_line,  # Use template line from metadata if available
                    macro_name.split('.')[-1]  # Extract simple name
                ))
                self.current_generated_lineno += len(expanded_nodes)

            return expanded_nodes
        else:
            # Handle function templates
            macro_func = macro_info['func']
            
            # Extract arguments from the decorator call
            call_args, call_kwargs = self._extract_call_arguments(decorator_call)

            # Map AST arguments to macro function parameter names and evaluate them
            macro_func_args_for_exec = {}
            macro_signature = inspect.signature(macro_func)
            param_names = list(macro_signature.parameters.keys())

            # Prepare execution globals for evaluating arguments
            exec_globals_for_args = self._prepare_execution_environment(macro_func, {})
            
            for i, param_name in enumerate(param_names):
                if i < len(call_args):
                    # Evaluate the AST node to get the actual value
                    try:
                        evaluated_arg = _evaluate_ast_node(call_args[i], exec_globals_for_args)
                        macro_func_args_for_exec[param_name] = evaluated_arg
                    except Exception as e:
                        # If evaluation fails, pass the AST node as is
                        macro_func_args_for_exec[param_name] = call_args[i]
                elif param_name in call_kwargs:
                    # Evaluate the AST node to get the actual value
                    try:
                        evaluated_kwarg = _evaluate_ast_node(call_kwargs[param_name], exec_globals_for_args)
                        macro_func_args_for_exec[param_name] = evaluated_kwarg
                    except Exception as e:
                        # If evaluation fails, pass the AST node as is
                        macro_func_args_for_exec[param_name] = call_kwargs[param_name]
                # Default values are handled by the macro's own AST execution if present

            # Pass the function as a special argument to the macro
            macro_func_args_for_exec['__decorated_function__'] = func_node
            macro_func_args_for_exec['call_node'] = decorator_call
            
            # Create and populate a MacroExpansion object for function decorator macros
            original_location = SourceLocation(filename=self.filepath, lineno=decorator_call.lineno, col_offset=decorator_call.col_offset)
            macro_expansion = MacroExpansion(
                macro_name=macro_name,
                original_location=original_location,
                template_args=macro_func_args_for_exec
            )
            self.debug_info.macro_expansions.append(macro_expansion)

            # Execute the macro's Python logic to get the expanded AST nodes
            expanded_nodes = self._execute_macro_logic_ast(macro_name, macro_func, macro_func_args_for_exec)

            # Update the MacroExpansion with the expanded nodes
            macro_expansion.expanded_nodes = expanded_nodes

            # Fix locations for the new nodes and set them to the original function's location
            for n in expanded_nodes:
                ast.copy_location(n, func_node)
                ast.fix_missing_locations(n)
                
                # Attach a SourceReference to the node after setting its location
                if hasattr(n, 'lineno') and hasattr(n, 'col_offset'):
                    end_lineno = n.end_lineno if hasattr(n, 'end_lineno') else n.lineno
                    end_col_offset = n.end_col_offset if hasattr(n, 'end_col_offset') else n.col_offset + 1
                    
                    # Get the original source text for this node if possible
                    original_text = ""
                    if self.source_code:
                        source_lines = self.source_code.splitlines()
                        if 1 <= n.lineno <= len(source_lines):
                            line = source_lines[n.lineno - 1]
                            # For simplicity, we'll use the whole line as the original text
                            # A more sophisticated implementation could extract the exact text
                            original_text = line
                    
                    # Use the macro context to create the source reference if available
                    macro_context = None
                    if hasattr(self, '_current_macro_exec_globals') and '__macro_context__' in self._current_macro_exec_globals:
                        macro_context = self._current_macro_exec_globals['__macro_context__']
                    
                    # For decorator macros, the reference should point to the decorator line, not the function line
                    decorator_lineno = decorator_call.lineno if hasattr(decorator_call, 'lineno') else func_node.lineno
                    
                    if macro_context:
                        # Create a source reference pointing to the decorator location
                        source_ref = SourceReference(
                            filename=self.filepath,
                            lineno=decorator_lineno,
                            col_offset=decorator_call.col_offset if hasattr(decorator_call, 'col_offset') else 0,
                            end_lineno=end_lineno,
                            end_col_offset=end_col_offset,
                            original_text=original_text,
                            macro_name=macro_name
                        )
                        setattr(n, '_source_ref', source_ref)
                    else:
                        # Get the original source text for the decorator line if possible
                        decorator_text = ""
                        if self.source_code:
                            source_lines = self.source_code.splitlines()
                            if 1 <= decorator_lineno <= len(source_lines):
                                decorator_text = source_lines[decorator_lineno - 1]
                        
                        setattr(n, '_source_ref', SourceReference(
                            filename=self.filepath,
                            lineno=decorator_lineno,
                            col_offset=decorator_call.col_offset if hasattr(decorator_call, 'col_offset') else 0,
                            end_lineno=end_lineno,
                            end_col_offset=end_col_offset,
                            original_text=decorator_text,
                            macro_name=macro_name
                        ))

            # Update source map
            if expanded_nodes:
                # Check if the nodes have template source line metadata
                template_line = func_node.lineno  # Default to function definition line
                if expanded_nodes and hasattr(expanded_nodes[0], '_template_source_line'):
                    template_line = expanded_nodes[0]._template_source_line
                
                start_line = self.current_generated_lineno
                self.macro_call_locations.append((
                    start_line,
                    self.filepath,
                    template_line,  # Use template line from metadata if available
                    macro_name.split('.')[-1]  # Extract simple name
                ))
                self.current_generated_lineno += len(expanded_nodes)

            return expanded_nodes

    def visit_With(self, node: ast.With) -> Union[ast.With, List[ast.AST]]:
        """
        Overrides ast.NodeTransformer.visit_With to handle quasi_quote_literal and CAPTURE_CODE context managers.
        
        For quasi_quote_literal: Parses the body of the with statement as raw AST nodes, assigns this list 
        of nodes to the target variable specified in quasi_quote_literal, and replaces the with statement 
        with an ast.Assign node.
        
        For CAPTURE_CODE: Transforms the with block to capture code as AST nodes.
        """
        # First, visit the children to ensure any nested transformations are applied
        self.generic_visit(node)
        
        # Check if this is a quasi_quote_literal context manager
        for item in node.items:
            # Check for direct Name reference (with quasi_quote_literal as target:)
            if isinstance(item.context_expr, ast.Name) and item.context_expr.id == 'quasi_quote_literal':
                return self._handle_quasi_quote_literal(node, item)
            # Check for Call reference (with quasi_quote_literal() as target: or with quasi_quote_literal("target") as target:)
            elif isinstance(item.context_expr, ast.Call) and isinstance(item.context_expr.func, ast.Name) and item.context_expr.func.id == 'quasi_quote_literal':
                return self._handle_quasi_quote_literal(node, item)
            # Check if this is a CAPTURE_CODE context manager
            elif isinstance(item.context_expr, ast.Name) and item.context_expr.id == 'CAPTURE_CODE':
                return self._handle_capture_code(node, item)
            elif isinstance(item.context_expr, ast.Call) and isinstance(item.context_expr.func, ast.Name) and item.context_expr.func.id == 'CAPTURE_CODE':
                return self._handle_capture_code(node, item)
        
        # If not a special context manager, return the node as-is
        return node

    def _handle_quasi_quote_literal(self, node: ast.With, item: ast.withitem) -> List[ast.AST]:
        """
        Handle quasi_quote_literal context manager.
        """
        # Use the shared utility function
        assign_node = handle_quasi_quote_literal(node, item)
        
        # Return the assignment node as a list
        return [assign_node]

    def _handle_capture_code(self, node: ast.With, item: ast.withitem) -> List[ast.AST]:
        """
        Handle CAPTURE_CODE context manager.
        Captures the body of the with statement as AST nodes and adds them to the
        current macro accumulator. If an 'as' target is provided, it assigns the
        captured nodes to that target.
        """
        # Get the body of the with statement as AST nodes
        captured_body_nodes = node.body
        
        # Check if this is a call to CAPTURE_CODE and extract auto_capture parameter
        auto_capture = False
        if isinstance(item.context_expr, ast.Call):
            # Extract keyword arguments to find auto_capture
            for keyword in item.context_expr.keywords:
                if keyword.arg == 'auto_capture' and isinstance(keyword.value, ast.Constant):
                    auto_capture = keyword.value.value
                    break
        
        # If an 'as' target is provided (e.g., with CAPTURE_CODE() as var_name:)
        if item.optional_vars:
            if isinstance(item.optional_vars, ast.Name):
                target_var_name = item.optional_vars.id
                
                # Create an assignment node that assigns the captured AST nodes to the target variable
                # The captured_body_nodes are already AST nodes, so we just need to put them in a list.
                assign_node = ast.Assign(
                    targets=[ast.Name(id=target_var_name, ctx=ast.Store())],
                    value=ast.List(elts=captured_body_nodes, ctx=ast.Load())
                )
                ast.copy_location(assign_node, node)
                ast.fix_missing_locations(assign_node)
                
                # Return the assignment node as a list of statements
                return [assign_node]
            else:
                raise ValueError("CAPTURE_CODE 'as' target must be a simple variable name")
        else:
            # If auto_capture is True, return the captured nodes directly
            # This allows them to be processed as part of the accumulator automatically
            if auto_capture:
                # Make sure all nodes have proper locations and are valid
                for captured_node in captured_body_nodes:
                    ast.fix_missing_locations(captured_node)
                return captured_body_nodes
            else:
                # If no 'as' target and auto_capture is False, explicitly generate QUASI_QUOTE_BLOCK calls for each statement.
                # This is the behavior expected by tests like test_capture_code_basic.
                qqb_calls = []
                for stmt in captured_body_nodes:
                    # Create a Call node for QUASI_QUOTE_BLOCK(stmt)
                    qqb_call = ast.Call(
                        func=ast.Name(id='QUASI_QUOTE_BLOCK', ctx=ast.Load()),
                        args=[stmt],
                        keywords=[]
                    )
                    # Wrap the call in an Expr statement
                    qqb_expr = ast.Expr(value=qqb_call)
                    ast.copy_location(qqb_expr, stmt) # Copy location from the original statement
                    ast.fix_missing_locations(qqb_expr)
                    qqb_calls.append(qqb_expr)
                
                # Make sure all nodes have proper locations and are valid
                for node in qqb_calls:
                    ast.fix_missing_locations(node)
                
                # Return the list of generated QUASI_QUOTE_BLOCK calls
                return qqb_calls

    def _replace_placeholders_in_ast(self, node: ast.AST) -> ast.AST:
        """
        Replaces placeholder values in AST nodes with their actual values from exec_globals.
        """
        class PlaceholderReplacer(ast.NodeTransformer):
            def __init__(self, exec_globals):
                self.exec_globals = exec_globals

            def visit_Name(self, node):
                # If it's a Load context and the name exists in exec_globals, replace with constant
                if isinstance(node.ctx, ast.Load) and node.id in self.exec_globals:
                    value = self.exec_globals[node.id]
                    
                    # If the value is an AST Constant node, extract its value
                    actual_value = value
                    if isinstance(value, ast.Constant):
                        actual_value = value.value
                    
                    # Check if it's a special macro-related name that should not be replaced
                    is_special_name = (
                        (hasattr(actual_value, '__module__') and 
                        'py_ast_templates' in str(actual_value.__module__)) or
                        node.id in ['ast', 'Placeholder', 'macro_template', 'QUASI_QUOTE_BLOCK', 'AST_ACCUMULATOR_BLOCK']
                    )
                    
                    if not is_special_name:
                        # Replace with constant if it's a simple value
                        if isinstance(actual_value, (int, float, str, bool, type(None))):
                            # Preserve location information
                            new_node = ast.Constant(value=actual_value)
                            ast.copy_location(new_node, node)
                            return new_node
                        # For other types, keep as is for now
                return node

        # Create replacer with current macro environment
        replacer = PlaceholderReplacer(self._current_macro_exec_globals if hasattr(self, '_current_macro_exec_globals') else {})
        return replacer.visit(node)