"""
ast_template_demo.py

A demonstration of the idiomatic, AST-first approach to code generation
using the `@ast_template` decorator, avoiding string manipulation.
"""

import textwrap
from py_ast_templates import (
    macro_template,
    ast_template,
    AST_ACCUMULATOR_BLOCK,
    MacroExpander,
    Placeholder,
    QUASI_QUOTE_BLOCK,
    gensym,
)
from py_ast_templates.registry import create_isolated_registry

# --- AST Template Definition ---

@ast_template
def safe_division_template(result_var, numerator, denominator, exception_var):
    """
    This is an AST template. It looks like a Python function, but it's
    never executed. Instead, its AST is captured. The arguments
    `result_var`, `numerator`, etc., act as "holes" in the template that
    will be filled with the values or AST nodes passed to `.apply()`.
    """
    try:
        result_var = numerator / denominator
    except ZeroDivisionError as exception_var:
        print("Error: Division by zero!")
        result_var = None

# --- Top-Level Macro Definition ---

@macro_template
def safe_division_macro_ast(
    result_var: Placeholder[str],
    numerator: Placeholder,
    denominator: Placeholder
):
    """
    This top-level macro instantiates the `safe_division_template`.
    """
    with AST_ACCUMULATOR_BLOCK():
        # Create a hygienic variable for the exception.
        exception_var = gensym('e')

        # Apply the template, filling in the "holes".
        # The macro system should be smart enough to know that `result_var`
        # is being used as a variable name (a Store context) and not a
        # string literal, and that `exception_var` is a hygienic symbol.
        generated_nodes = safe_division_template.apply(
            result_var=result_var,
            numerator=numerator,
            denominator=denominator,
            exception_var=exception_var
        )
        
        # Emit the generated nodes.
        QUASI_QUOTE_BLOCK(generated_nodes)


def run_demo():
    """
    Sets up the macro expander and runs the demonstration.
    """
    registry = create_isolated_registry("ast_template_demo")
    registry.register_template("safe_division_macro_ast", safe_division_macro_ast)
    
    # The context for the macro expander needs the @ast_template function.
    expander_context = {
        'safe_division_template': safe_division_template
    }
    expander = MacroExpander(macro_registry=registry, global_context=expander_context)

    # The source code to be transformed.
    source_code = textwrap.dedent("""
        e = "This is the user's 'e' variable."

        print("--- Performing safe division (10 / 2) ---")
        safe_division_macro_ast("my_result", 10, 2)
        print(f"Result: {my_result}")
        print(f"User's 'e' variable is unchanged: {e}")

        print("\\n--- Performing safe division (10 / 0) ---")
        safe_division_macro_ast("my_result_2", 10, 0)
        print(f"Result: {my_result_2}")
        print(f"User's 'e' variable is unchanged: {e}")
    """)
    
    print("="*50)
    print("Running Demo: Idiomatic AST-first Generation")
    print("="*50)
    
    print("--- Source Code ---")
    print(source_code)

    expanded_code, _ = expander.expand_macros(source_code)
    
    print("--- Expanded Code ---")
    print(expanded_code)
    
    print("--- Executing Expanded Code ---")
    # The context for the final execution needs the variables
    # that the expanded code will use.
    exec_context = {}
    exec(expanded_code, exec_context)


if __name__ == "__main__":
    run_demo()
