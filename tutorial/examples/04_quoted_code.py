import ast
import textwrap
from py_ast_templates import macro_template, quasi_quote_literal, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast

@macro_template
def my_macro_with_quoted_code():
    """
    Demonstrates capturing AST using quasi_quote_literal.
    """
    with AST_ACCUMULATOR_BLOCK():
        # 1. Capture the AST of a nested function directly
        with quasi_quote_literal() as nested_func_ast_nodes:
            def _nested_helper(arg1, arg2):
                result = arg1 + arg2
                return result

        # nested_func_ast_nodes is now a list of AST nodes representing `_nested_helper`
        # This list can be spliced into the main AST accumulator.
        # print("Splicing nested function definition...")
        QUASI_QUOTE_BLOCK(nested_func_ast_nodes)

        # 2. Capture other AST fragments, like an expression
        with quasi_quote_literal() as expression_ast:
            value = 1 + 2 * 3
            print(f"Calculated value: {value}")

        # expression_ast will contain the AST for `value = 1 + 2 * 3` and the print statement
        # print("Splicing expression and print statement...")
        QUASI_QUOTE_BLOCK(expression_ast)

        # 3. Capture a simple statement
        with quasi_quote_literal() as simple_statement_ast:
            print("This is a simple quoted statement.")
        
        # print("Splicing simple statement...")
        QUASI_QUOTE_BLOCK(simple_statement_ast)


if __name__ == "__main__":
    print("--- Expanding 'my_macro_with_quoted_code' ---")
    
    macro_call_source = textwrap.dedent("""
    my_macro_with_quoted_code()
    """)
    
    expander = MacroExpander(global_context=globals(), filepath="04_quoted_code.py")
    expanded_code, _ = expander.expand_macros(macro_call_source)
    
    print("\n--- Generated AST ---")
    generated_ast = ast.parse(expanded_code)
    print(ast.dump(generated_ast, indent=4))

    print("\n--- Executing Generated Code ---")
    compiled_code = compile_ast(generated_ast)
    exec_ast(compiled_code, globals(), locals())
    print("Example run successfully!")
