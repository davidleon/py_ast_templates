"""
Test cases for Tutorial 14: Registry System - Isolated Environments and Advanced Features

These tests verify that the registry isolation system works as described in the tutorial.
"""

import ast
from py_ast_templates import macro_template, AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK
from py_ast_templates.registry import create_isolated_registry, registry_context, template_registry
from py_ast_templates.macro_system import MacroExpander


def test_registry_isolation_basic():
    """Test basic registry isolation functionality."""
    
    # Create isolated registries for different modules
    math_registry = create_isolated_registry("math_operations")
    string_registry = create_isolated_registry("string_operations")

    # Define macros in the math registry
    with registry_context(math_registry):
        @macro_template
        def math_calculation(x, y):
            with AST_ACCUMULATOR_BLOCK():
                QUASI_QUOTE_BLOCK(ast.Assign(
                    targets=[ast.Name(id='result', ctx=ast.Store())],
                    value=ast.BinOp(
                        left=ast.Constant(value=x),
                        op=ast.Add(),
                        right=ast.Constant(value=y)
                    )
                ))
                QUASI_QUOTE_BLOCK(ast.Expr(
                    value=ast.Call(
                        func=ast.Name(id='print', ctx=ast.Load()),
                        args=[ast.Constant(value=f'Math result: {x + y}')],  
                        keywords=[]
                    )
                ))

    # Define macros in the string registry
    with registry_context(string_registry):
        @macro_template  
        def string_operation(text):
            with AST_ACCUMULATOR_BLOCK():
                QUASI_QUOTE_BLOCK(ast.Assign(
                    targets=[ast.Name(id='processed', ctx=ast.Store())],
                    value=ast.Call(
                        func=ast.Attribute(
                            value=ast.Constant(value=text),
                            attr='upper',
                            ctx=ast.Load()
                        ),
                        args=[],
                        keywords=[]
                    )
                ))
                QUASI_QUOTE_BLOCK(ast.Expr(
                    value=ast.Call(
                        func=ast.Name(id='print', ctx=ast.Load()),
                        args=[ast.Constant(value=f'String result: {text.upper()}')],  
                        keywords=[]
                    )
                ))

    # Test math registry
    with registry_context(math_registry):
        expander = MacroExpander(global_context=globals())
        source = "math_calculation(10, 5)"
        result, _ = expander.expand_macros(source)
        assert "result = 10 + 5" in result
        assert "Math result: 15" in result

    # Test string registry  
    with registry_context(string_registry):
        expander = MacroExpander(global_context=globals())
        source = "string_operation('hello')"
        result, _ = expander.expand_macros(source)
        assert "processed = 'hello'.upper()" in result
        assert "String result: HELLO" in result


def test_registry_context_switching():
    """Test switching between different registry contexts."""
    
    registry1 = create_isolated_registry("registry1")
    registry2 = create_isolated_registry("registry2")
    
    with registry_context(registry1):
        @macro_template
        def macro_in_registry1():
            with AST_ACCUMULATOR_BLOCK():
                QUASI_QUOTE_BLOCK(ast.parse("print('from registry 1')").body[0])
    
    with registry_context(registry2):
        @macro_template
        def macro_in_registry2():
            with AST_ACCUMULATOR_BLOCK():
                QUASI_QUOTE_BLOCK(ast.parse("print('from registry 2')").body[0])

    # Test registry 1
    with registry_context(registry1):
        expander = MacroExpander(global_context=globals())
        result, _ = expander.expand_macros("macro_in_registry1()")
        assert "from registry 1" in result
    
    # Test registry 2
    with registry_context(registry2):
        expander = MacroExpander(global_context=globals())
        result, _ = expander.expand_macros("macro_in_registry2()")
        assert "from registry 2" in result


def test_registry_creation():
    """Test basic registry creation and context functionality."""
    
    # Create a test registry
    test_registry = create_isolated_registry("test_registry")
    
    # Verify it's different from the default
    assert test_registry is not template_registry
    
    # Test that we can switch to it
    with registry_context(test_registry):
        # Registry context should be active
        pass  # Just test that the context manager works


def test_registry_isolated_creation():
    """Test that isolated registries are truly separate."""
    
    registry_a = create_isolated_registry("registry_a")
    registry_b = create_isolated_registry("registry_b")
    
    # They should be different objects
    assert registry_a is not registry_b
    
    # They should have different names
    # This is a simple verification that they're separate entities
    assert registry_a.name == "registry_a"
    assert registry_b.name == "registry_b"
    
    # Both should start with empty templates
    assert len(registry_a.templates) == 0
    assert len(registry_b.templates) == 0