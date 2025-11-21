import ast
import textwrap
from py_ast_templates import macro_template, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK, structure_template
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast

@structure_template
def print_message_structure(message: str):
    """
    A structure template to generate a print statement.
    """
    print_ast = ast.Expr(value=ast.Call(
        func=ast.Name(id='print', ctx=ast.Load()),
        args=[ast.Constant(value=message)],
        keywords=[]
    ))
    return [print_ast]

@structure_template
def assign_value_structure(var_name: str, value: int):
    """
    A structure template to generate an assignment statement.
    """
    assign_ast = ast.Assign(
        targets=[ast.Name(id=var_name, ctx=ast.Store())],
        value=ast.Constant(value=value)
    )
    return [assign_ast]

@macro_template(auto_transform=True)
def auto_sugar_macro(name: str, initial_value: int):
    """
    Macro demonstrating automatic syntax sugar.
    Calls to structure templates within this macro will be automatically
    transformed into QUASI_QUOTE_BLOCK emissions.
    """
    with AST_ACCUMULATOR_BLOCK():
        # These calls will be automatically transformed by MacroExpander
        # to: nodes = print_message_structure(...); QUASI_QUOTE_BLOCK(nodes)
        print_message_structure(f"Starting process for {name}")
        assign_value_structure("counter", initial_value)
        print_message_structure(f"Counter initialized to {initial_value}")
        assign_value_structure("double_value", initial_value * 2)
        print_message_structure(f"Double value calculated: {initial_value * 2}")

if __name__ == "__main__":
    # Register structure templates and the macro
    from py_ast_templates.registry import template_registry
    template_registry.register_template("print_message_structure", print_message_structure)
    template_registry.register_template("assign_value_structure", assign_value_structure)
    template_registry.register_template("auto_sugar_macro", auto_sugar_macro)
    
    print("--- Expanding 'auto_sugar_macro' ---")
    
    macro_call_source = textwrap.dedent("""
    auto_sugar_macro("ProcessorA", 10)
    """)
    
    expander = MacroExpander(global_context=globals(), filepath="09_automatic_syntax_sugar_demo.py")
    expanded_code, _ = expander.expand_macros(macro_call_source)
    
    print("\n--- Generated AST ---")
    generated_ast = ast.parse(expanded_code)
    print(ast.dump(generated_ast, indent=4))

    print("\n--- Executing Generated Code ---")
    compiled_code = compile_ast(generated_ast)
    exec_ast(compiled_code, globals(), locals())
    print("Example run successfully!")
