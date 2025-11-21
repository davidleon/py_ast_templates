"""
hygienic_macro_demo.py

A demonstration of hygienic macros and composability using `gensym` and 
`@structure_template`.
"""

import textwrap
import ast
from py_ast_templates import (
    macro_template,
    structure_template,
    AST_ACCUMULATOR_BLOCK,
    MacroExpander,
    Placeholder,
    QUASI_QUOTE_BLOCK,
    gensym,
)
from py_ast_templates.registry import create_isolated_registry

# --- Reusable, Composable, Structural Template ---

@structure_template
def create_safe_division_block(numerator, denominator, result_var):
    """
    This is a structural template. It's a reusable, composable function that
    returns a list of AST nodes. It is NOT a top-level macro itself.

    It uses `gensym` to create a "hygienic" variable for the exception. This
    ensures that the generated code will not accidentally conflict with any
    variable named 'e' that might exist in the user's code.
    """
    # Create a guaranteed-unique variable name for the exception.
    exception_var = gensym('e')

    # QUASI_QUOTE_BLOCK with an f-string generates the desired AST.
    # The `.id` attribute of the gensym'd variable is used to insert the
    # unique name into the code.
    QUASI_QUOTE_BLOCK(f"""
try:
    {result_var} = {numerator} / {denominator}
except ZeroDivisionError as {exception_var.id}:
    print(f"Error: Division by zero!")
    {result_var} = None
""")

# --- Top-Level Macro Definition ---

@macro_template
def safe_division_macro(
    result_var: Placeholder[str],
    numerator: Placeholder,
    denominator: Placeholder
):
    """
    This is the top-level macro that users will call.
    It composes and uses the `create_safe_division_block` structural template.
    """
    with AST_ACCUMULATOR_BLOCK():
        # Call the structural template to get the list of AST nodes.
        safe_division_nodes = create_safe_division_block(
            numerator, denominator, result_var
        )
        # Emit the generated nodes into the macro's output.
        QUASI_QUOTE_BLOCK(safe_division_nodes)


def run_demo():
    """
    Sets up the macro expander and runs the demonstration.
    """
    # Set up a registry and expander
    registry = create_isolated_registry("hygiene_demo")
    registry.register_template("safe_division_macro", safe_division_macro)
    expander = MacroExpander(macro_registry=registry)

    # --- Run the Demo ---
    # We define a variable 'e' in the calling scope to prove that the
    # hygienic `gensym` variable in the macro does not conflict with it.
    source_code = """e = "This is the user's 'e' variable. It should not be affected."

print("--- Performing safe division (10 / 2) ---")
safe_division_macro("my_result", 10, 2)
print(f"Result: {my_result}")
print(f"User's 'e' variable is unchanged: {e}")

print("\\n--- Performing safe division (10 / 0) ---")
safe_division_macro("my_result_2", 10, 0)
print(f"Result: {my_result_2}")
print(f"User's 'e' variable is unchanged: {e}")
"""
    
    print("="*50)
    print("Running Demo: Hygienic Macro with @structure_template")
    print("="*50)
    
    print("--- Source Code ---")
    print(source_code)

    # The context must contain any helper functions the macro needs.
    context = {
        'create_safe_division_block': create_safe_division_block
    }
    expanded_code, _ = expander.expand_macros(source_code, global_context=context)
    
    print("--- Expanded Code (notice the unique variable for the exception) ---")
    print(expanded_code)
    
    print("--- Executing Expanded Code ---")
    # We must also provide the context for the final execution.
    exec(expanded_code, context)


if __name__ == "__main__":
    run_demo()
