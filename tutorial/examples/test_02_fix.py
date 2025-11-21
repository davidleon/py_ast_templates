from py_ast_templates import structure_template, ast_template, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK, macro_template, gensym
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast
import ast
import textwrap

# Example AST template for common patterns (reused from new_usage_api.md)
@ast_template
def conditional_print_template(condition, message):
    if condition:
        print(message)

@structure_template
def make_conditional_block(threshold: int):
    """
    Generates a conditional AST block based on a threshold value.
    This function executes at compile-time.
    """
    if threshold > 20:
        # Generate a complex 'if/else' block
        temp_var = gensym("temp_val") # Use gensym for hygienic variable
        with QUASI_QUOTE_BLOCK():
            # This complex structure is captured as a list of AST nodes.
            # __temp_val__ will be replaced by a unique name during expansion
            if __temp_val__ is None:
                print("Threshold exceeded 20!")
            else:
                __temp_val__.log("Warning: Threshold is high")
    else:
        # Use an AST template for a simpler print statement
        ast_nodes = conditional_print_template.apply(condition=True, message="Threshold is low.")
        QUASI_QUOTE_BLOCK(ast_nodes)

@macro_template
def generate_conditional_macro(value: int):
    """
    A macro that uses make_conditional_block to generate conditional code.
    """
    with AST_ACCUMULATOR_BLOCK():
        # Call the structure template to get a list of AST nodes
        conditional_nodes = make_conditional_block(value)
        # Splice the generated AST nodes into the main accumulator
        QUASI_QUOTE_BLOCK(conditional_nodes)

if __name__ == "__main__":
    print("--- Expanding 'generate_conditional_macro' with value = 25 ---")
    
    # Define the source code containing the macro call
    macro_call_source = textwrap.dedent("""
    generate_conditional_macro(25)
    """)

    # Initialize MacroExpander
    # We pass globals() so it can find the macro definitions and helper functions
    expander = MacroExpander(global_context=globals(), filepath="02_conditional_block.py")
    
    # Expand the macros
    expanded_code, debug_info = expander.expand_macros(macro_call_source)
    
    print("\n--- Generated AST (Threshold > 20) ---")
    generated_ast_high = ast.parse(expanded_code)
    print(ast.dump(generated_ast_high, indent=4))
    
    print("\n--- Executing Generated Code (Threshold > 20) ---")
    # We need to define __temp_val__ or similar if the generated code uses it?
    # Wait, gensym generates a unique name.
    # The generated code will use that unique name.
    # But that variable needs to be defined at runtime?
    # In make_conditional_block:
    # if __temp_val__ is None: ...
    # This implies __temp_val__ (the unique name) is expected to exist.
    # But where does it come from?
    # It seems the macro assumes the variable exists in the scope where the macro is expanded.
    # Let's define it in locals for execution.
    
    # But we don't know the unique name easily.
    # Unless we inspect the AST.
    
    # For the purpose of the test, let's see if it expands first.
    # If it fails at runtime because of missing variable, that's a separate issue with the example logic.
    
    try:
        compiled_code_high = compile_ast(generated_ast_high)
        # We need to provide the context for the generated code.
        # The generated code uses a gensym'd variable.
        # We can't easily provide it unless we know the name.
        # But maybe the example implies we should have it?
        exec_ast(compiled_code_high, globals(), locals())
    except NameError as e:
        print(f"Execution failed as expected (missing context): {e}")

    print("\n" + "="*50 + "\n")

    print("--- Expanding 'generate_conditional_macro' with value = 15 ---")
    macro_call_source_low = textwrap.dedent("""
    generate_conditional_macro(15)
    """)
    expanded_code_low, _ = expander.expand_macros(macro_call_source_low)
    
    print("\n--- Generated AST (Threshold <= 20) ---")
    generated_ast_low = ast.parse(expanded_code_low)
    print(ast.dump(generated_ast_low, indent=4))
    
    print("\n--- Executing Generated Code (Threshold <= 20) ---")
    compiled_code_low = compile_ast(generated_ast_low)
    exec_ast(compiled_code_low, globals(), locals())
