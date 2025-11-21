import ast
import textwrap
from py_ast_templates import macro_template, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.easy_ast import easy_ast_template
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast

@easy_ast_template
def generate_greeting(name: str):
    """
    An easy AST template that generates a print statement.
    """
    print(f"Hello, {name}!")
    message = f"Welcome, {name}!"
    print(message)

@easy_ast_template
def generate_calculation(x: int, y: int):
    """
    An easy AST template that generates a simple calculation.
    """
    result = x * y + 5
    print(f"The result is: {result}")

@macro_template
def easy_ast_macro(user_name: str, num1: int, num2: int):
    """
    Macro demonstrating the use of easy_ast_template.
    """
    with AST_ACCUMULATOR_BLOCK():
        # Use the easy_ast_template directly
        greeting_nodes = generate_greeting(user_name)
        QUASI_QUOTE_BLOCK(greeting_nodes)

        # Use another easy_ast_template
        calculation_nodes = generate_calculation(num1, num2)
        QUASI_QUOTE_BLOCK(calculation_nodes)

if __name__ == "__main__":
    print("--- Expanding 'easy_ast_macro' ---")
    
    macro_call_source = textwrap.dedent("""
    easy_ast_macro("Alice", 10, 5)
    """ ) 
    
    expander = MacroExpander(global_context=globals(), filepath="07_easy_ast_template_demo.py")
    expanded_code, _ = expander.expand_macros(macro_call_source)
    
    print("\n--- Generated AST ---")
    generated_ast = ast.parse(expanded_code)
    print(ast.dump(generated_ast, indent=4))

    print("\n--- Executing Generated Code ---")
    compiled_code = compile_ast(generated_ast)
    exec_ast(compiled_code, globals(), locals())
    print("Example run successfully!")
