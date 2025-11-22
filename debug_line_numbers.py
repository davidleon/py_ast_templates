#!/usr/bin/env python3
"""
Debug script to see what line numbers are in quasi_quote_literal AST nodes.
"""

import ast
from py_ast_templates.macro_system import macro_template, AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK
from py_ast_templates.quoting import quasi_quote_literal
from py_ast_templates.registry import create_isolated_registry

test_registry = create_isolated_registry("test_line_numbers")

@macro_template(registry=test_registry)
def test_macro(divisor: int):
    """Test macro to see line numbers."""
    with quasi_quote_literal() as generated_code:
        def _generated_function():
            result = 10 / divisor  # Line 17
            print(f'Result: {result}')  # Line 18
    
    # Debug: print what line numbers are in the generated_code
    for node in generated_code:
        print(f"Top-level node: {node.__class__.__name__}, lineno={getattr(node, 'lineno', None)}")
        for child in ast.walk(node):
            if hasattr(child, 'lineno'):
                print(f"  Child: {child.__class__.__name__}, lineno={child.lineno}")
    
    with AST_ACCUMULATOR_BLOCK():
        QUASI_QUOTE_BLOCK(generated_code)

if __name__ == "__main__":
    from py_ast_templates.macro_system import MacroExpander
    
    source = "test_macro(0)"
    expander = MacroExpander(filepath="debug_line_numbers.py", macro_registry=test_registry)
    expanded_code, debug_info = expander.expand_macros(source)
    
    print("\n=== Expanded Code ===")
    print(expanded_code)
