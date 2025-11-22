import ast
from typing import List, Any, Dict, Tuple, Union

from .debug import SourceLocation
from .quoting import _evaluate_ast_node


class QuasiQuoteBlockLineInjector(ast.NodeTransformer):
    """
    Injects the source line number into QUASI_QUOTE_BLOCK calls.
    This allows QUASI_QUOTE_BLOCK to tag generated nodes with their origin line.
    """
    def visit_Call(self, node):
        if isinstance(node.func, ast.Name) and node.func.id == 'QUASI_QUOTE_BLOCK':
            if hasattr(node, 'lineno'):
                keyword = ast.keyword(
                    arg='_source_line',
                    value=ast.Constant(value=node.lineno)
                )
                node.keywords.append(keyword)
        return self.generic_visit(node)


class _MacroHelpers:
    def __init__(self, expander_instance: 'MacroExpander'):
        self.expander = expander_instance
        
    @property
    def QuasiQuoteBlockLineInjector(self):
        return QuasiQuoteBlockLineInjector

    def resolve_macro_name(self, macro_name: str) -> str:
        """Helper to resolve the full module path for a macro name."""
        full_macro_name = None
        
        effective_local_context = getattr(self.expander, '_effective_local_context', self.expander.local_context)
        effective_global_context = getattr(self.expander, '_effective_global_context', self.expander.global_context)
        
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
            
        if full_macro_name in self.expander.macro_registry.templates:
            return full_macro_name
            
        if macro_name in self.expander.macro_registry.templates:
            return macro_name
            
        return full_macro_name

    def extract_call_arguments(self, call_node: ast.Call) -> Tuple[List[Any], Dict[str, Any]]:
        """
        Helper to extract arguments from an ast.Call node.
        For macro expansion, these arguments are now expected to be AST nodes,
        not evaluated Python values.
        """
        args = []
        kwargs = {}
        for arg_node in call_node.args:
            args.append(arg_node)
        for kw in call_node.keywords:
            kwargs[kw.arg] = kw.value
        return args, kwargs

    def sanitize_locations(self, node: ast.AST):
        """
        Ensure that all nodes have valid line numbers and end line numbers.
        This fixes issues where end_lineno < lineno, which causes compile() to fail.
        """
        for child in ast.walk(node):
            # Only fix if the attribute exists but might have a bad value
            if hasattr(child, 'lineno') and hasattr(child, 'end_lineno'):
                if child.end_lineno is not None and child.lineno is not None:
                    if child.end_lineno < child.lineno:
                        child.end_lineno = child.lineno
            
            if hasattr(child, 'col_offset') and hasattr(child, 'end_col_offset'):
                if child.end_col_offset is not None and child.col_offset is not None:
                    if child.lineno == child.end_lineno and child.end_col_offset < child.col_offset:
                        child.end_col_offset = child.col_offset

    def replace_placeholders_in_ast(self, node: ast.AST) -> ast.AST:
        """
        Replaces placeholder values in AST nodes with their actual values from exec_globals.
        """
        class PlaceholderReplacer(ast.NodeTransformer):
            def __init__(self, exec_globals):
                self.exec_globals = exec_globals

            def visit_Name(self, node):
                if isinstance(node.ctx, ast.Load) and node.id in self.exec_globals:
                    value = self.exec_globals[node.id]
                    
                    actual_value = value
                    if isinstance(value, ast.Constant):
                        actual_value = value.value
                    
                    is_special_name = (
                        (hasattr(actual_value, '__module__') and 
                        'py_ast_templates' in str(actual_value.__module__)) or
                        node.id in ['ast', 'Placeholder', 'macro_template', 'QUASI_QUOTE_BLOCK', 'AST_ACCUMULATOR_BLOCK']
                    )
                    
                    if not is_special_name:
                        if isinstance(actual_value, (int, float, str, bool, type(None))):
                            new_node = ast.Constant(value=actual_value)
                            ast.copy_location(new_node, node)
                            return new_node
                return node

        replacer = PlaceholderReplacer(self.expander._current_macro_exec_globals if hasattr(self.expander, '_current_macro_exec_globals') else {})
        return replacer.visit(node)