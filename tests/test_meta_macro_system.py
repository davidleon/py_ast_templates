"""
Test for meta-macro system implementation.
"""
import ast
import textwrap
from py_ast_templates import (
    Placeholder, macro_template, MacroExpander, QUASI_QUOTE_BLOCK, 
    AST_ACCUMULATOR_BLOCK, structure_template
)
from py_ast_templates.core import source_preserving_decorator
from py_ast_templates.registry import create_isolated_registry


# --- Simple Structure Template to Generate Print AST ---

@source_preserving_decorator
@structure_template
def print_template(message: str):
    """Simple structure template to generate print AST."""
    print_ast = ast.Expr(value=ast.Call(
        func=ast.Name(id='print', ctx=ast.Load()),
        args=[ast.Constant(value=message)],
        keywords=[]
    ))
    return [print_ast]


# --- Test Macro with Auto-Transform ---

@macro_template(auto_transform=True)
def test_macro():
    with AST_ACCUMULATOR_BLOCK():
        print_template("Hello World")  # Should be transformed automatically


# Create a registry for testing
test_registry = create_isolated_registry("test")

def test_meta_macro_system():
    # Register the templates
    test_registry.register_template("print_template", print_template)
    test_registry.register_template("test_macro", test_macro)

    # Now test the expansion
    expander = MacroExpander(macro_registry=test_registry, global_context=globals(), local_context=locals())

    # Source code to expand
    source_code = "test_macro()"

    # Expand the macro
    expanded_code, _ = expander.expand_macros(source_code)

    print("Original source:")
    print(source_code)
    print("\nExpanded code:")
    print(repr(expanded_code))
    print(expanded_code)

    # Let's also run the expanded code to see if it works
    if expanded_code.strip():
        print("\nExecuting expanded code:")
        exec(expanded_code)
    else:
        print("\nExpanded code is empty - no output to execute")

if __name__ == "__main__":
    test_meta_macro_system()



