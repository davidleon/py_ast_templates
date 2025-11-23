import ast
import textwrap
from py_ast_templates import macro_template, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.core import source_preserving_decorator
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast
from py_ast_templates.debug_utils import print_template_error_hint
from py_ast_templates.registry import create_isolated_registry
from py_ast_templates.quoting import quasi_quote_literal
import sys
import io
from contextlib import redirect_stdout

# Create an isolated registry for this example
example_registry = create_isolated_registry("debugging_demo")

@source_preserving_decorator
@macro_template(registry=example_registry)
def buggy_macro(divisor: int):
    """
    A macro that generates code with a potential ZeroDivisionError.
    """
    with quasi_quote_literal() as generated_code:
        def _generated_function():
            result = 10 / divisor  # expected exception
            print(f'Result: {result}')
    
    with AST_ACCUMULATOR_BLOCK():
        QUASI_QUOTE_BLOCK(generated_code)
        # Also emit a call to execute the function
        QUASI_QUOTE_BLOCK("_generated_function()")

@source_preserving_decorator
@macro_template(registry=example_registry)
def another_buggy_macro(value: int):
    """
    A macro that generates code with a potential TypeError.
    """
    with quasi_quote_literal() as generated_code:
        def _generated_function():
            message = "Hello" + value  # expected exception
            print(message)
    
    with AST_ACCUMULATOR_BLOCK():
        QUASI_QUOTE_BLOCK(generated_code)
        # Also emit a call to execute the function
        QUASI_QUOTE_BLOCK("_generated_function()")

if __name__ == "__main__":
    print("--- Demonstrating Debugging Features ---")

    # --- Test Case 1: ZeroDivisionError ---
    print("\n--- Test Case 1: ZeroDivisionError ---")
    macro_call_source_1 = textwrap.dedent("""
    buggy_macro(0) # This call will cause an error
    """ ) 
    
    expander_1 = MacroExpander(global_context=globals(), filepath="10_debugging_demo.py", macro_registry=example_registry)
    
    try:
        expanded_code_1, debug_info_1 = expander_1.expand_macros(macro_call_source_1)
        
        print("\n--- Generated AST (Test 1) ---")
        generated_ast_1 = ast.parse(expanded_code_1)
        print(ast.dump(generated_ast_1, indent=4))

        print("\n--- Executing Generated Code (Test 1) ---")
        compiled_code_1 = compile_ast(generated_ast_1)
        
        # Capture stdout to prevent print_template_error_hint from polluting output
        f = io.StringIO()
        with redirect_stdout(f):
            try:
                exec_ast(compiled_code_1, globals(), locals())
            except Exception as e:
                print(f"\nCaught runtime error: {type(e).__name__}: {e}")
                print_template_error_hint(e, expander_1, __file__)
        output = f.getvalue()
        print(output)

    except Exception as e:
        print(f"\nError during macro expansion (Test 1): {type(e).__name__}: {e}")

    # --- Test Case 2: TypeError ---
    print("\n--- Test Case 2: TypeError ---")
    macro_call_source_2 = textwrap.dedent("""
    another_buggy_macro(123) # This call will cause an error
    """ )
    
    expander_2 = MacroExpander(global_context=globals(), filepath="10_debugging_demo.py", macro_registry=example_registry)
    
    try:
        expanded_code_2, debug_info_2 = expander_2.expand_macros(macro_call_source_2)
        print("\n--- Generated AST (Test 2) ---")
        generated_ast_2 = ast.parse(expanded_code_2)
        print(ast.dump(generated_ast_2, indent=4))

        print("\n--- Executing Generated Code (Test 2) ---")
        compiled_code_2 = compile_ast(generated_ast_2)
        
        # Capture stdout
        f = io.StringIO()
        with redirect_stdout(f):
            try:
                exec_ast(compiled_code_2, globals(), locals())
            except Exception as e:
                print(f"\nCaught runtime error: {type(e).__name__}: {e}")
                print_template_error_hint(e, expander_2, __file__)
        output = f.getvalue()
        print(output)

    except Exception as e:
        print(f"\nError during macro expansion (Test 2): {type(e).__name__}: {e}")
    
    print("\nDemo completed! The errors caught above demonstrate the debugging features.")
    print("Example run successfully!")
