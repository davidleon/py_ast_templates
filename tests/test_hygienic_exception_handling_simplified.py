import ast
import textwrap
import pytest
from py_ast_templates.core import Placeholder, source_preserving_decorator, structure_template
from py_ast_templates.macro_system import macro_template, MacroExpander, gensym, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.registry import create_isolated_registry

@structure_template 
def try_except_structure(user_code: Placeholder[str], handler_choice: Placeholder[str]):
    """Structure template that creates a try-except block with hygienic exception variable."""
    exception_var = gensym("e")
    
    # Parse the user code
    user_code_ast = ast.parse(textwrap.dedent(user_code)).body
    
    # Create the handler based on choice
    handler_body = []
    if handler_choice == "log_and_reraise":
        handler_body = [
            ast.Expr(value=ast.Call(
                func=ast.Name(id='print', ctx=ast.Load()),
                args=[ast.Constant(value=f"Error: {exception_var.id}")],
                keywords=[]
            )),
            ast.Raise(exc=None, cause=None)
        ]
    elif handler_choice == "log_and_return_none":
        handler_body = [
            ast.Expr(value=ast.Call(
                func=ast.Name(id='print', ctx=ast.Load()),
                args=[ast.Constant(value=f"Warning: {exception_var.id}")],
                keywords=[]
            )),
            ast.Return(value=ast.Constant(value=None))
        ]
    else:
        raise ValueError(f"Unknown handler choice: {handler_choice}")
    
    # Create the try-except structure using AST directly for more control
    try_except_ast = ast.Try(
        body=user_code_ast,
        handlers=[
            ast.ExceptHandler(
                type=ast.Name(id='Exception', ctx=ast.Load()),
                name=exception_var.id,
                body=handler_body
            )
        ],
        orelse=[],
        finalbody=[]
    )
    
    return [try_except_ast]

@source_preserving_decorator
@macro_template
def safe_execute(user_code: Placeholder[str], handler_type: Placeholder[str] = "log_and_reraise"):
    """Simple macro that wraps user code in a try-except block."""
    with AST_ACCUMULATOR_BLOCK():
        # Use the structure template to generate the try-except block
        try_except_nodes = try_except_structure(user_code, handler_type)
        QUASI_QUOTE_BLOCK(try_except_nodes)

# Create a module-level registry for this test file
test_registry = create_isolated_registry("test_hygienic_exception_handling_simplified")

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

def test_hygienic_exception_handling_simplified():
    """
    Tests the simplified hygienic exception handling macro.
    """
    expander = create_test_expander(safe_execute, global_context=globals(), local_context=locals(), filepath=__file__)
    
    test_source = textwrap.dedent("""
        print("Starting simplified test")
        safe_execute("raise ValueError('Test exception')", "log_and_reraise")
        print("Finished simplified test")
    """)
    
    expanded_code, _ = expander.expand_macros(test_source)
    print("\n--- Original Source ---")
    print(test_source)
    print("\n--- Expanded Code ---")
    print(expanded_code)

    # Check that the macro call is gone
    assert "safe_execute(" not in expanded_code
    
    # Check for the structure of the try-except block
    assert "try:" in expanded_code
    assert "except Exception as " in expanded_code
    
    # Check that the old name is NOT in the except clause
    assert "except Exception as exception_var:" not in expanded_code
    
    # Check for the surrounding print statements
    assert "print('Starting simplified test')" in expanded_code
    assert "print('Finished simplified test')" in expanded_code

    # Additionally, check that the user_code is present in the expanded code
    assert "raise ValueError('Test exception')" in expanded_code

    print("\nSimplified hygienic exception handling test passed!")

if __name__ == "__main__":
    test_hygienic_exception_handling_simplified()