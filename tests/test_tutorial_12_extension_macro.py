"""
Test cases for Tutorial 12: Extension Macro System - Advanced Transformations

These tests verify that the extension macro system works as described in the tutorial.
"""

import ast
from py_ast_templates import macro_template, structure_template, AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK
from py_ast_templates.extension_macro import macro_extension
from py_ast_templates.generic_extension_macro import generic_macro_extension
from py_ast_templates.macro_system import MacroExpander


@structure_template
def assignment_template(var_name, value):
    """Generate an assignment statement."""
    import ast
    QUASI_QUOTE_BLOCK(ast.Assign(
        targets=[ast.Name(id=var_name, ctx=ast.Store())],
        value=ast.Constant(value=value)
    ))


def test_extension_macro_basic_structure():
    """Test that extension macro decorators can be applied without error."""

    # Create an extension macro that adds debug printing - just test it can be defined
    @macro_extension(name="debug_extension_test", priority=10)
    def simple_extension_transformer(call_node):
        """A simple extension that just returns the node unchanged."""
        return call_node

    @macro_template
    def simple_extension_macro():
        with AST_ACCUMULATOR_BLOCK():
            nodes = assignment_template("x", 42)
            QUASI_QUOTE_BLOCK(nodes)

    # Test that the macro works with the extension registered
    expander = MacroExpander(global_context=globals())
    source = "simple_extension_macro()"
    result, _ = expander.expand_macros(source)
    assert "x = 42" in result


def test_generic_extension_macro_basic():
    """Test that generic extension macro decorators can be applied."""

    # Create a generic extension - just test it can be defined
    @generic_macro_extension(
        name="simple_generic_extension", 
        condition=lambda node: isinstance(node, ast.With),
        priority=5
    )
    def simple_generic_transformer(with_node):
        """A simple generic extension that just returns the node unchanged."""
        return with_node

    @macro_template
    def generic_extension_macro():
        with AST_ACCUMULATOR_BLOCK():
            nodes = assignment_template("y", 24)
            QUASI_QUOTE_BLOCK(nodes)

    # Test that the macro works with the generic extension registered
    expander = MacroExpander(global_context=globals())
    source = "generic_extension_macro()"
    result, _ = expander.expand_macros(source)
    assert "y = 24" in result


def test_extension_macro_decorator_registration():
    """Test that extension macro decorators register functions properly."""
    from py_ast_templates.extension_macro import extension_macro_registry
    
    @macro_extension(name="test_registration", priority=100)
    def test_transformer(call_node):
        return call_node

    # Check that the extension was registered
    extension_info = extension_macro_registry.get_extension_macro("test_registration")
    assert extension_info is not None
    assert extension_info.name == "test_registration"
    assert extension_info.priority == 100