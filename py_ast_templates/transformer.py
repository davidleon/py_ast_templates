import ast
import inspect
import uuid
from typing import List, Tuple, Dict, Any
import builtins
import logging
from typing import Any, Dict, List, Optional, Type, Union

from .core import Placeholder
from .registry import template_registry
from .compiler import compile_ast, exec_ast
from .source_map import SourceMap, SourceMapEntry

class ContextSplicer(ast.NodeTransformer):
    """
    An AST transformer responsible for hygiene enforcement and finalization.
    It iteratively replaces UniqueName objects with unique identifier strings
    and resolves any remaining AST generation commands.
    """
    def __init__(self):
        self.changes_made = False
        self.unique_name_map: Dict[str, str] = {} # Maps UniqueName.id to generated string

    def visit_Call(self, node: ast.Call) -> Any:
        # Check for calls to __PPTMS_HYGIENIC_SUBSTITUTION__
        if (isinstance(node.func, ast.Name) and
                node.func.id == '__PPTMS_HYGIENIC_SUBSTITUTION__'):
            if len(node.args) == 2 and \
               isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str) and \
               isinstance(node.args[1], ast.Constant) and isinstance(node.args[1].value, str):
                
                original_name = node.args[0].value
                context_type = node.args[1].value # e.g., 'Load', 'Store', 'Del'
                # NOTE: This relies on the exact string representation of AST context class names.
                # This is a brittle dependency.

                # Ensure a unique name is generated for this original_name if not already mapped
                if original_name not in self.unique_name_map:
                    self.unique_name_map[original_name] = f"__spliced_{uuid.uuid4().hex[:8]}__"
                    self.changes_made = True # A new unique name was generated

                new_name_id = self.unique_name_map[original_name]
                
                # Create a new ast.Name node with the correct context
                if context_type == 'Load':
                    return ast.Name(id=new_name_id, ctx=ast.Load())
                elif context_type == 'Store':
                    return ast.Name(id=new_name_id, ctx=ast.Store())
                elif context_type == 'Del':
                    return ast.Name(id=new_name_id, ctx=ast.Del())
                else:
                    # Fallback or error for unknown context
                    return ast.Name(id=new_name_id, ctx=ast.Load()) # Default to Load
            
        return self.generic_visit(node)


def get_placeholder_type(annotation: Any) -> Optional[Type]:
    if hasattr(annotation, '__origin__') and annotation.__origin__ is Placeholder:
        return annotation.__args__[0]
    return None

def get_placeholder_default(param: inspect.Parameter) -> Any:
    if param.default is not inspect.Parameter.empty:
        return param.default
    return None

class TemplateSyntaxError(SyntaxError):
    """Custom exception for syntax errors detected during macro template transformation."""
    pass

class TemplateASTTransformer(ast.NodeTransformer):
    def __init__(self, template_name: str, user_args: Dict[str, Any]):
        self.template_name = template_name # Store the template name
        self.template_registry = template_registry # Use the global instance
        self.template_info = self.template_registry.get_template(template_name)
        self.user_args = user_args
        self.macro_context = {} # For _macro_context variables
        self.source_map = SourceMap() # Initialize SourceMap

        # Scope tracking
        # Each element in the stack is a dict: {'locals': set, 'args': set}
        self.scope_stack: List[Dict[str, set]] = []
        self._push_scope() # Global scope for the template function itself

        # Populate initial scope with template function's arguments
        for arg_name in self.template_info['args_metadata'].keys():
            self.scope_stack[-1]['args'].add(arg_name)

        self.current_placeholder_values: Dict[str, Any] = {}
        self._process_template_args()

    def _push_scope(self):
        self.scope_stack.append({'locals': set(), 'args': set()})

    def _pop_scope(self):
        if len(self.scope_stack) > 1: # Don't pop the initial global scope
            self.scope_stack.pop()

    def _process_template_args(self):
        for param_name, param_metadata in self.template_info['args_metadata'].items():
            if param_metadata['is_placeholder']:
                if param_name not in self.user_args:
                    default_value = param_metadata['default']
                    if default_value is not None:
                        self.current_placeholder_values[param_name] = default_value
                    else:
                        raise ValueError(f"Missing required argument for Placeholder '{param_name}'")
                else:
                    self.current_placeholder_values[param_name] = self.user_args[param_name]
            elif param_name in self.user_args:
                self.macro_context[param_name] = self.user_args[param_name]

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.FunctionDef:
        # Add function arguments to the current scope (which is the function's own scope)
        self._push_scope()
        for arg in node.args.args:
            self.scope_stack[-1]['args'].add(arg.arg)
        
        # If this is a nested function, add its name to the *parent* scope's locals.
        # Otherwise, if it's a top-level function, its name is implicitly available.
        # For now, let's assume any FunctionDef encountered is a local definition
        # within the current scope.
        if len(self.scope_stack) > 1: # If there's a parent scope
            self.scope_stack[-2]['locals'].add(node.name) # Add to parent's locals
        else: # Top-level function (the macro itself)
            self.scope_stack[-1]['locals'].add(node.name) # Add to its own locals

        # Remove Placeholder type hints from arguments
        for arg in node.args.args:
            if isinstance(arg.annotation, ast.Subscript) and \
               isinstance(arg.annotation.value, ast.Name) and \
               arg.annotation.value.id == 'Placeholder':
                arg.annotation = None # Remove the type hint
        # Visit the function body to find local variables
        # We need to do a pre-pass or use a separate visitor to collect locals
        # before visiting the body for transformations. For now, generic_visit will handle it.
        self.generic_visit(node)
        self._pop_scope()
        return node

    def visit_Assign(self, node: ast.Assign) -> ast.Assign:
        # Add assigned variables to the current scope's locals
        for target in node.targets:
            if isinstance(target, ast.Name):
                self.scope_stack[-1]['locals'].add(target.id)
        self.generic_visit(node)
        return node

    def visit_Nonlocal(self, node: ast.Nonlocal) -> ast.AST:
        # Raise a SyntaxError when 'nonlocal' keyword is used in macro templates
        raise TemplateSyntaxError("'nonlocal' keyword is not supported in macro templates.")

    def visit_Global(self, node: ast.Global) -> ast.AST:
        # Raise a SyntaxError when 'global' keyword is used in macro templates
        raise TemplateSyntaxError("'global' keyword is not supported in macro templates.")

    def _interpret_dynamic_expressions(self, node: ast.AST) -> ast.AST:
        if isinstance(node, ast.Name):
            # Ignore AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK, inspect, and quasi_quote_literal as they are special constructs or built-ins
            if node.id == 'AST_ACCUMULATOR_BLOCK' or node.id == 'QUASI_QUOTE_BLOCK' or node.id == 'inspect' or node.id == 'quasi_quote_literal':
                return node
            
            # 1. Check local/argument scope first
            is_local_or_arg = False
            current_scope = self.scope_stack[-1]
            if node.id in current_scope['locals'] or node.id in current_scope['args']:
                is_local_or_arg = True
            
            if is_local_or_arg:
                return node

            # 2. Check placeholder values
            if node.id in self.current_placeholder_values:
                value = self.current_placeholder_values[node.id]
                new_node = ast.Constant(value=value)
                ast.copy_location(new_node, node) # Copy lineno and col_offset
                return new_node

            # 3. Check macro context variables
            if node.id in self.macro_context:
                value = self.macro_context[node.id]
                new_node = ast.Constant(value=value)
                ast.copy_location(new_node, node)
                return new_node

            # 4. Check special names (ast, Placeholder, macro_template, etc.)
            if node.id in ['ast', 'Placeholder', 'macro_template', 'gensym', 'UniqueName', 'QUASI_QUOTE_BLOCK', 'AST_ACCUMULATOR_BLOCK', 'quasi_quote_literal', 'inspect', 'get_global_macro_context', 'source_preserving_decorator']:
                return node

            # 5. Check built-ins (lowest priority)
            if hasattr(builtins, node.id):
                return node
            
            raise TemplateSyntaxError(f"Unhandled variable '{node.id}' in template. Variables must be Placeholders, built-ins, local, arguments, or from _macro_context.")

        return node

    def visit(self, node: ast.AST) -> ast.AST:
        original_lineno = getattr(node, 'lineno', None)
        
        # Apply dynamic expression interpretation only to Name nodes in Load context
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            transformed_node = self._interpret_dynamic_expressions(node)
        else:
            # For other nodes, or Name nodes not in Load context, proceed with normal traversal
            transformed_node = super().visit(node)
        
        # Record source map entry if line numbers are available
        # NOTE: Source map generation for AST transformations is inherently complex and can be inaccurate.
        # The accuracy depends on ast.fix_missing_locations and the line number handling of the unparser.
        if original_lineno is not None and getattr(transformed_node, 'lineno', None) is not None:
            # Use the absolute definition line number of the macro function as the base
            macro_def_lineno = self.template_info['absolute_def_lineno']
            relative_template_lineno = original_lineno - macro_def_lineno

            self.source_map.add_entry(
                template_name=self.template_name,
                template_line=relative_template_lineno,
                generated_line=transformed_node.lineno
            )
        return transformed_node

    def transform(self) -> ast.AST:
        # The template_info.func_ast is the AST of the macro template function (e.g., error_template)
        # Apply transformations directly to the macro template function's AST.
        transformed_func_ast = self.visit(self.template_info['func_ast'])
        transformed_func_ast.decorator_list = [] # Remove decorators from the transformed function AST
        return transformed_func_ast