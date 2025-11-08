import ast
import pytest
import textwrap
import sys
import os

# Add the parent directory to sys.path to import py_ast_templates


from py_ast_templates.core import Placeholder, source_preserving_decorator, structure_template
from py_ast_templates.macro_system import macro_template, MacroExpander, gensym, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.quoting import quasi_quote_literal
from py_ast_templates.registry import create_isolated_registry

# --- New Style Macro Definition using new API ---

@source_preserving_decorator
@structure_template
def exception_handler_structure(handler_choice: str):
    """Structure template that creates exception handler body based on choice."""
    exception_var = gensym("e")
    
    # Create AST nodes directly for different handler types to avoid execution issues
    handler_body = []
    
    if handler_choice == "log_and_reraise":
        handler_body = [
            ast.Expr(value=ast.Call(
                func=ast.Name(id='print', ctx=ast.Load()),
                args=[ast.Constant(value=f"Error occurred: {exception_var.id}")],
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
    
    # Return the handler body AST nodes
    return handler_body

@source_preserving_decorator
@structure_template
def try_catch_structure(user_code_str: str, handler_body_ast: list):
    """Structure template that creates a try-catch block with the given handler body."""
    # Parse the user code string into AST nodes
    user_code_parsed = ast.parse(textwrap.dedent(user_code_str)).body
    
    # Create the exception variable name (we'll use a placeholder here and replace it later)
    exception_var_name = gensym("e")
    
    # Create the try-except block using AST manipulation
    try_except_ast = ast.Try(
        body=user_code_parsed,
        handlers=[
            ast.ExceptHandler(
                type=ast.Name(id='Exception', ctx=ast.Load()),
                name=exception_var_name.id,
                body=handler_body_ast
            )
        ],
        orelse=[],
        finalbody=[]
    )
    
    # Return the try-except AST node
    return [try_except_ast]

@source_preserving_decorator
@macro_template
def simple_try_catch(user_code_str: Placeholder[str], handler_choice: Placeholder[str]):
    """New style macro that creates a try-catch block with dynamic handler."""
    # Get the handler body from the structure template
    handler_body_ast = exception_handler_structure(handler_choice)
    
    # Get the try-catch structure from the structure template
    try_catch_ast_nodes = try_catch_structure(user_code_str, handler_body_ast)
    
    with AST_ACCUMULATOR_BLOCK():
        # Emit the constructed AST nodes
        QUASI_QUOTE_BLOCK(try_catch_ast_nodes)

# Create a module-level registry for this test file
test_registry = create_isolated_registry("test_simple_exception_handling_new_style")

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

# --- New Style Test Case ---
def test_simple_exception_handling_new_style():
    expander = create_test_expander(simple_try_catch, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Create a proper source code string that the macro can parse
    test_source = """
# This is a simple test case
simple_try_catch("print('Hello, world!')", "log_and_return_none")
"""
    test_source = textwrap.dedent(test_source)
    
    # Expand the macros
    expanded_code, _ = expander.expand_macros(test_source)

    print("\n--- Original Source ---")
    print(test_source)
    print("\n--- Expanded Code ---")
    print(expanded_code)

    assert "try:" in expanded_code
    assert "except Exception as __e_" in expanded_code # Check for gensym'd var
    assert "Warning:" in expanded_code # Check for log message
    assert "return None" in expanded_code
    assert "print('Hello, world!')" in expanded_code  # Single quotes in generated code
    assert "simple_try_catch" not in expanded_code

if __name__ == "__main__":
    test_simple_exception_handling_new_style()