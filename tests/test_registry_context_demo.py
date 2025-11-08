"""
Demo file showing how the new registry context system works.
"""
import pytest
from py_ast_templates.registry import create_isolated_registry, registry_context, macro_template, template_registry
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.core import Placeholder, source_preserving_decorator
from py_ast_templates.quoting import AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK
import ast


def test_registry_context_demo():
    """Demonstrate how registry_context works."""
    
    # Create an isolated registry
    my_registry = create_isolated_registry("demo_registry")
    
    # Define a template that will be registered in the context
    with registry_context(my_registry):
        @macro_template
        def demo_template(value: Placeholder[int]):
            with AST_ACCUMULATOR_BLOCK():
                result_ast = ast.Assign(
                    targets=[ast.Name(id='result', ctx=ast.Store())],
                    value=ast.Constant(value=value * 2)
                )
                QUASI_QUOTE_BLOCK(result_ast)
    
    # Verify the template was registered in our registry, not the global one
    assert 'demo_template' in my_registry.templates
    assert 'demo_template' not in template_registry.templates
    
    print("Registry context demo passed!")


def test_macro_expander_uses_context_registry():
    """Test that MacroExpander automatically uses the current registry context."""
    
    # Create an isolated registry
    test_registry = create_isolated_registry("test_expander")
    
    # Define and register a template in the context
    with registry_context(test_registry):
        @macro_template
        def context_template(value: Placeholder[int]):
            with AST_ACCUMULATOR_BLOCK():
                result_ast = ast.Assign(
                    targets=[ast.Name(id='ctx_result', ctx=ast.Store())],
                    value=ast.Constant(value=value + 10)
                )
                QUASI_QUOTE_BLOCK(result_ast)
        
        # Create expander without explicitly passing registry
        # It should automatically use the context registry
        expander = MacroExpander()
        
        # Test that the macro is available
        test_source = "context_template(5)"
        expanded_code, _ = expander.expand_macros(test_source)
        
        # Check that the macro was expanded correctly
        assert "ctx_result" in expanded_code
        assert "15" in expanded_code  # 5 + 10 = 15
    
    print("MacroExpander context registry test passed!")


if __name__ == "__main__":
    test_registry_context_demo()
    test_macro_expander_uses_context_registry()
    print("All registry context demos passed!")