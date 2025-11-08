import ast
import textwrap
import pytest
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.registry import create_isolated_registry
from py_ast_templates.core import Placeholder, source_preserving_decorator
from py_ast_templates.quoting import AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK

# Test macro that adds logging to a function
def add_logging(prefix: Placeholder[str]):
    """Macro that adds logging to a decorated function."""
    # Get the decorated function from the special argument
    decorated_func = __decorated_function__
    
    with AST_ACCUMULATOR_BLOCK() as acc:
        # Create a print statement before the function
        log_call = ast.Expr(
            value=ast.Call(
                func=ast.Name(id='print', ctx=ast.Load()),
                args=[ast.Constant(value=f"{prefix}: Calling function {decorated_func.name}")],
                keywords=[]
            )
        )
        QUASI_QUOTE_BLOCK(log_call)
        
        # Add the original function
        QUASI_QUOTE_BLOCK(decorated_func)
        
        # Create a print statement after the function
        log_call2 = ast.Expr(
            value=ast.Call(
                func=ast.Name(id='print', ctx=ast.Load()),
                args=[ast.Constant(value=f"{prefix}: Function {decorated_func.name} completed")],
                keywords=[]
            )
        )
        QUASI_QUOTE_BLOCK(log_call2)

# Create a module-level registry for this test file
test_registry = create_isolated_registry("test_decorator_simple")

def create_test_expander(template_func, global_context=None, local_context=None, filepath="<string>"):
    """Create a MacroExpander with the module-level registry containing the given template."""
    # Register the template in the module-level registry if not already registered
    template_name = f"{template_func.__module__}.{template_func.__name__}"
    if template_name not in test_registry.templates:
        test_registry.register_template(template_name, template_func)
    
    # Create and return the expander with the module-level registry
    return MacroExpander(
        global_context=global_context, 
        local_context=local_context, 
        filepath=filepath, 
        macro_registry=test_registry
    )

@pytest.fixture(autouse=True)
def reset_registry():
    """Reset the module template registry before each test to ensure isolation."""
    # Store the original templates
    original_templates = test_registry.backup()
    yield
    # Restore the original templates after each test
    test_registry.restore(original_templates)

def test_decorator_macro_with_args():
    """Test decorator macro with arguments."""
    # Create a macro expander using our test registry
    expander = create_test_expander(add_logging, global_context=globals(), local_context=locals(), filepath=__file__)
    
    source_code = textwrap.dedent("""
        @add_logging("DEBUG")
        def calculate(x, y):
            return x + y
    """)
    
    expanded_code, _ = expander.expand_macros(source_code)
    
    print("Expanded code:")
    print(repr(expanded_code))
    print(expanded_code)
    
    # Check that the expansion worked
    assert "print('DEBUG: Calling function calculate')" in expanded_code
    assert "def calculate(x, y):" in expanded_code
    assert "return x + y" in expanded_code
    assert "print('DEBUG: Function calculate completed')" in expanded_code
    # Make sure the decorator is removed
    assert "@add_logging" not in expanded_code
    
    print("Decorator macro with arguments test passed!")

if __name__ == "__main__":
    test_decorator_macro_with_args()
    print("Test completed!")