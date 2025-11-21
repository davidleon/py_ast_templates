import ast
import textwrap
from py_ast_templates import macro_template, CAPTURE_CODE, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK, quasi_quote_literal # Added quasi_quote_literal
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast

@macro_template
def my_macro_with_capture_code():
    """
    Demonstrates using CAPTURE_CODE context manager.
    """
    with AST_ACCUMULATOR_BLOCK():
        # CAPTURE_CODE automatically captures the AST of the statements inside the block
        # and splices them into the accumulator.
        with CAPTURE_CODE(auto_capture=True):
            print("--- Start of captured block ---")
            value = 10
            result = value * 2 + 5
            print(f"Result is: {result}")
            
            def inner_helper(x):
                return x * x
            
            print(f"Square of 5 is: {inner_helper(5)}")
            print("--- End of captured block ---")

        # You can still use explicit QUASI_QUOTE_BLOCK if needed
        with quasi_quote_literal() as explicit_quoted_nodes: # Fixed this part
            print("This is explicitly quoted.")
        QUASI_QUOTE_BLOCK(explicit_quoted_nodes) # Fixed this part

if __name__ == "__main__":
    print("--- Expanding 'my_macro_with_capture_code' ---")
    
    macro_call_source = textwrap.dedent("""
    my_macro_with_capture_code()
    """)
    
    expander = MacroExpander(global_context=globals(), filepath="05_capture_code_demo.py")
    expanded_code, _ = expander.expand_macros(macro_call_source)
    expander.expand_and_execute(macro_call_source,direct_ast_debug=True)
    print("\n--- Generated AST ---")
    generated_ast = ast.parse(expanded_code)
    print(ast.dump(generated_ast, indent=4))

    print("\n--- Executing Generated Code ---")
    compiled_code = compile_ast(generated_ast)
    exec_ast(compiled_code, globals(), locals())
    print("Example run successfully!")
