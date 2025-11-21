import ast
import textwrap
from py_ast_templates import macro_template, macro_template_class, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK, ast_template
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast

@ast_template
def print_list_template(items_list_name):
    """
    AST template to print a list.
    """
    print(f"Items: {items_list_name}")

@macro_template_class
class ListBuilderMacro:
    """
    A class macro that builds a list of items and generates code to print it.
    """
    def __init__(self, initial_item: str = "Start"):
        self.items = [initial_item]

    def add_item(self, item: str):
        self.items.append(item)

    def __call__(self, list_name: str = "my_list"):
        """
        The __call__ method is executed during macro expansion to generate AST.
        """
        with AST_ACCUMULATOR_BLOCK():
            # Create a list assignment
            QUASI_QUOTE_BLOCK(f"{list_name} = {self.items!r}")
            # Print the list using an AST template
            QUASI_QUOTE_BLOCK(print_list_template(list_name))

@macro_template
def generate_list_code():
    """
    Macro to demonstrate using ListBuilderMacro.
    """
    with AST_ACCUMULATOR_BLOCK():
        builder = ListBuilderMacro("Apple")
        builder.add_item("Banana")
        builder.add_item("Cherry")
        
        # Call the class macro instance to generate code
        builder("fruit_list")

        # Another instance
        another_builder = ListBuilderMacro("Carrot")
        another_builder.add_item("Daikon")
        another_builder("veg_list")


if __name__ == "__main__":
    print("--- Expanding 'generate_list_code' ---")
    
    macro_call_source = textwrap.dedent("""
    generate_list_code()
    """ ) 
    
    expander = MacroExpander(global_context=globals(), filepath="06_class_macro_demo.py")
    expanded_code, _ = expander.expand_macros(macro_call_source)
    
    print("\n--- Generated AST ---")
    generated_ast = ast.parse(expanded_code)
    print(ast.dump(generated_ast, indent=4))

    print("\n--- Executing Generated Code ---")
    compiled_code = compile_ast(generated_ast)
    exec_ast(compiled_code, globals(), locals())
    print("Example run successfully!")
