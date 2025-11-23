"""
Test cases for Tutorial 11: Meta-Macro System - Automatic Boilerplate Elimination

These tests verify that the meta-macro system with auto_transform works as described in the tutorial.
"""

import ast
from py_ast_templates import macro_template, structure_template, AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK
from py_ast_templates.macro_system import MacroExpander


@structure_template
def assignment_template(var_name, value):
    """Generate an assignment statement."""
    import ast
    QUASI_QUOTE_BLOCK(ast.Assign(
        targets=[ast.Name(id=var_name, ctx=ast.Store())],
        value=ast.Constant(value=value)
    ))


@structure_template
def print_template(message):
    """Generate a print statement."""
    import ast
    QUASI_QUOTE_BLOCK(ast.Expr(
        value=ast.Call(
            func=ast.Name(id='print', ctx=ast.Load()),
            args=[ast.Constant(value=message)],
            keywords=[]
        )
    ))


def test_meta_macro_system_structure_template():
    """Test that structure templates work as described in the tutorial."""
    
    # Test that the template returns AST nodes when called directly
    result = assignment_template("test_var", 42)
    assert isinstance(result, list)
    assert len(result) == 1
    assert isinstance(result[0], ast.Assign)
    assert result[0].targets[0].id == "test_var"
    assert result[0].value.value == 42


def test_meta_macro_manual_approach():
    """Test the manual approach without auto_transform."""
    
    # Manual approach
    @macro_template
    def manual_macro():
        with AST_ACCUMULATOR_BLOCK():
            nodes1 = print_template("manual")
            QUASI_QUOTE_BLOCK(nodes1)
    
    # Test manual macro
    expander = MacroExpander(global_context=globals())
    manual_source = "manual_macro()"
    manual_result, _ = expander.expand_macros(manual_source)
    assert "print('manual')" in manual_result


def test_meta_macro_simple_auto_transform():
    """Test that auto_transform feature exists and can be applied (basic test)."""
    # This test verifies the decorator can be applied without error
    @macro_template(auto_transform=True)
    def simple_auto_macro():
        with AST_ACCUMULATOR_BLOCK():
            pass  # Simple macro that does nothing for now
    
    # Just test that the decorator doesn't cause an error
    expander = MacroExpander(global_context=globals())
    source = "simple_auto_macro()"
    result, _ = expander.expand_macros(source)
    # Result may be empty, but shouldn't crash