from py_ast_templates import macro_template, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK, ast_template
from py_ast_templates.transformer import TemplateASTTransformer
from py_ast_templates.compiler import compile_ast, exec_ast

@macro_template
def greet_macro(name: str):
    """
    A simple macro that generates a print statement.
    """
    @ast_template
    def print_msg(msg):
        print(msg)

    with AST_ACCUMULATOR_BLOCK():
        QUASI_QUOTE_BLOCK(print_msg(f"Hello, {name}!"))
        

if __name__ == "__main__":
    print("--- Expanding 'greet_macro' ---")
    from py_ast_templates.macro_system import MacroExpander
    import textwrap
    import ast

    # Define the source code containing the macro call
    macro_call_source = textwrap.dedent("""
    greet_macro("World")
    """)

    # Initialize MacroExpander
    # We pass the current file path so it can find the macro definitions
    expander = MacroExpander(filepath="01_simple_macro.py")
    
    # Expand the macros
    expanded_code, debug_info = expander.expand_macros(macro_call_source)
    
    print("\n--- Generated AST (simplified) ---")
    # For MacroExpander, expanded_code is already the source code, so parse it
    generated_ast_from_source = ast.parse(expanded_code)
    print(ast.dump(generated_ast_from_source, indent=4))

    print("\n--- Executing Generated Code ---")
    compiled_code = compile_ast(generated_ast_from_source)
    exec_ast(compiled_code, globals(), locals())
    print("Example run successfully!")