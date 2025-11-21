from py_ast_templates import ast_template, structure_template, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK, macro_template, gensym
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast
import ast
import textwrap

# 1. Define a simple AST template
@ast_template
def print_message_template(message):
    """
    An AST template that generates a print statement.
    """
    print(message)

# Template for hygienic variable usage
@ast_template
def process_data_template(data_var, msg_value):
    data_var = msg_value.upper()
    print(f"Processed data: {data_var}")

# 2. Use the AST template within a structure template
@structure_template
def print_structure(msg: str, prefix: str = "Info"):
    """
    A structure template that uses print_message_template.
    Demonstrates both direct call and explicit apply.
    """
    # Direct call syntax - more elegant and intuitive
    nodes_1 = print_message_template(f"{prefix}: {msg}")
    
    # Explicit apply method - also works
    nodes_2 = print_message_template.apply(message=f"DEBUG: {msg}")
    
    QUASI_QUOTE_BLOCK([nodes_1, nodes_2])

    # Example with gensym for hygienic assignment
    temp_var = gensym("data")
    
    # Use ast_template to safely substitute the hygienic variable
    nodes_3 = process_data_template.apply(data_var=temp_var, msg_value=msg)
    
    QUASI_QUOTE_BLOCK(nodes_3)

@macro_template
def generate_print_macro(input_message: str):
    """
    A macro that uses print_structure to generate print statements.
    """
    with AST_ACCUMULATOR_BLOCK():
        # Call the structure template to get the generated AST nodes
        print_nodes = print_structure(input_message, prefix="LOG")
        # Splice the nodes into the main macro output
        QUASI_QUOTE_BLOCK(print_nodes)

if __name__ == "__main__":
    print("--- Expanding 'generate_print_macro' ---")
    
    macro_call_source = textwrap.dedent("""
    generate_print_macro('hello from ast_template')
    """)
    
    expander = MacroExpander(global_context=globals(), filepath="03_print_template.py")
    expanded_code, _ = expander.expand_macros(macro_call_source)
    
    print("\n--- Generated AST ---")
    generated_ast = ast.parse(expanded_code)
    print(ast.dump(generated_ast, indent=4))

    print("\n--- Executing Generated Code ---")
    compiled_code = compile_ast(generated_ast)
    exec_ast(compiled_code, globals(), locals())
    print("Example run successfully!")
