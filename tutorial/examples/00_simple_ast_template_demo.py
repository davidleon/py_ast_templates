import ast
import textwrap
from py_ast_templates import macro_template, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK, ast_template
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast

@ast_template
def generate_greeting(name: str):
    print(f"Hello, {name}!")
    message = f"Welcome, {name}!"
    print(message)


@ast_template
def generate_calculation(x: int, y: int):
    result = x + y
    print(f"The result is {result}")

@macro_template
def simple_ast_template_demo(user_name: str, num1: int, num2: int):
    """
    Simple macro demonstrating the use of AST templates.
    """
    with AST_ACCUMULATOR_BLOCK():
        # Use the ast_template directly - this generates AST nodes
        greeting_nodes = generate_greeting(user_name)
        QUASI_QUOTE_BLOCK(greeting_nodes)

        # Use another ast_template
        calculation_nodes = generate_calculation(num1, num2)
        QUASI_QUOTE_BLOCK(calculation_nodes)

if __name__ == "__main__":
    print("--- Expanding 'simple_ast_template_demo' ---")
    
    macro_call_source = textwrap.dedent("""
    simple_ast_template_demo("Alice", 10, 5)
    """ ) 
    
    expander = MacroExpander(global_context=globals(), filepath="00_simple_ast_template_demo.py")
    expanded_code, _ = expander.expand_macros(macro_call_source)
    
    print("\n--- Generated AST ---")
    generated_ast = ast.parse(expanded_code)
    print(ast.dump(generated_ast, indent=4))

    print("\n--- Executing Generated Code ---")
    compiled_code = compile_ast(generated_ast)
    exec_ast(compiled_code, globals(), locals())
    print("Example run successfully!")
