import pytest
import ast
import textwrap
from py_ast_templates.core import Placeholder, source_preserving_decorator, structure_template
from py_ast_templates.macro_system import macro_template_class, MacroExpander, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK

# --- New Style Implementation using new API ---

@source_preserving_decorator
@structure_template
def print_statement_structure(message: str):
    """Structure template for a simple print statement."""
    print_ast = ast.Expr(value=ast.Call(
        func=ast.Name(id='print', ctx=ast.Load()),
        args=[ast.Constant(value=message)],
        keywords=[]
    ))
    QUASI_QUOTE_BLOCK([print_ast])

@source_preserving_decorator
@structure_template
def assignment_statement_structure(var_name: str, value):
    """Structure template for variable assignment."""
    assign_ast = ast.Assign(
        targets=[ast.Name(id=var_name, ctx=ast.Store())],
        value=ast.Constant(value=value)
    )
    QUASI_QUOTE_BLOCK([assign_ast])

# --- New Style Class-based Macro ---

@macro_template_class
class MyClassMacro:
    """New style class-based macro using the new API."""
    
    def __init__(self, name: str, value: int):
        self.name = name
        self.value = value

    def __call__(self) -> None:
        with AST_ACCUMULATOR_BLOCK():
            # Use structure templates to generate AST nodes
            print_nodes = print_statement_structure(f"Hello from {self.name} with value {self.value}")
            QUASI_QUOTE_BLOCK(print_nodes)
            
            assign_nodes = assignment_statement_structure('result_var', self.value * 2)
            QUASI_QUOTE_BLOCK(assign_nodes)

# --- New Style Test Case ---

def test_class_macro_expansion_new_style():
    """Test the new style class-based macro."""
    # Source code that calls the class macro
    source_code = textwrap.dedent("""
        MyClassMacro("TestMacro", 10)
    """)

    # Create MacroExpander instance
    expander = MacroExpander(filepath=__file__, global_context=globals(), local_context=locals())

    # Expand the macro
    expanded_code, _ = expander.expand_macros(source_code)

    print("\n--- Original Source ---")
    print(source_code)
    print("\n--- Expanded Code ---")
    print(expanded_code)

    # Assertions to check the expanded code
    assert "print('Hello from TestMacro with value 10')" in expanded_code
    assert 'result_var = 20' in expanded_code
    assert 'MyClassMacro("TestMacro", 10)' not in expanded_code # The macro call should be replaced

    print("\nNew style class macro expansion test passed!")

if __name__ == "__main__":
    test_class_macro_expansion_new_style()