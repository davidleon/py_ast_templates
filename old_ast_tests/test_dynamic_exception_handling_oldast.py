import ast
import pytest
import textwrap
import sys
import os


from py_ast_templates.macro_system import macro_template, MacroExpander, gensym, UniqueName, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.registry import template_registry

# --- Simple Macro Definition ---
@macro_template
def simple_try_catch(body_ast, handler_choice_ast):
    # 1. Generate the hygienic exception variable
    exception_var_name = gensym("e")

    # 2. Do all processing inside the accumulator block
    with AST_ACCUMULATOR_BLOCK():
        # Evaluate the AST nodes to get the actual values
        from py_ast_templates.quoting import _evaluate_ast_node
        handler_choice = _evaluate_ast_node(handler_choice_ast, globals())
        
        # 3. Dynamically choose the handler body (AST nodes)
        if handler_choice == "log_and_reraise":
            handler_body = [
                ast.Expr(value=ast.Call(
                    func=ast.Name(id='print', ctx=ast.Load()),
                    args=[ast.Constant(value=f"Error: {exception_var_name.id}")],  # Use .id to get the string
                    keywords=[]
                )),
                ast.Raise(exc=None, cause=None)
            ]
        elif handler_choice == "log_and_return_none":
            handler_body = [
                ast.Expr(value=ast.Call(
                    func=ast.Name(id='print', ctx=ast.Load()),
                    args=[ast.Constant(value=f"Warning: {exception_var_name.id}")],  # Use .id to get the string
                    keywords=[]
                )),
                ast.Return(value=ast.Constant(value=None))
            ]
        else:
            raise ValueError(f"Unknown handler choice: {handler_choice}")

        # 4. Construct the final AST structure and emit it
        try_except_ast = ast.Try(
            body=body_ast if isinstance(body_ast, list) else [body_ast],
            handlers=[
                ast.ExceptHandler(
                    type=ast.Name(id='Exception', ctx=ast.Load()),
                    name=exception_var_name.id,  # Use the string ID, not ast.Name
                    body=handler_body
                )
            ],
            orelse=[],
            finalbody=[]
        )
        
        # Emit the constructed AST node
        QUASI_QUOTE_BLOCK(try_except_ast)

# --- Test Case ---

def test_simple_exception_handling_log_and_reraise():
    # Register the macro template
    template_registry.register_template("simple_try_catch", simple_try_catch)
    
    expander = MacroExpander(filepath=__file__, global_context=globals(), local_context=locals())
    
    # Create a proper source code string that the macro can parse
    test_source = """
# This is a simple test case
simple_try_catch(
    print("Hello, world!"),
    "log_and_reraise"
)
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
    assert "Error:" in expanded_code # Check for log message
    assert "raise" in expanded_code
    assert "print('Hello, world!')" in expanded_code  # Single quotes in generated code
    assert "simple_try_catch" not in expanded_code

def test_simple_exception_handling_log_and_return_none():
    # Register the macro template
    template_registry.register_template("simple_try_catch", simple_try_catch)
    
    expander = MacroExpander(filepath=__file__, global_context=globals(), local_context=locals())
    
    # Create a simple test case
    test_source = """
# This is a simple test case for log and return none
simple_try_catch(
    print("result = 42"),
    "log_and_return_none"
)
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
    assert "print('result = 42')" in expanded_code  # Single quotes in generated code
    assert "simple_try_catch" not in expanded_code

# To run this test, we can simply execute the file or use pytest.
if __name__ == "__main__":
    pytest.main([__file__])
