"""
programmatic_demo.py

A demonstration of a fully programmatic, "zero string manipulation" workflow
using the new `expand_ast` method of the MacroExpander.
"""

import textwrap
import ast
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

# --- Template and Macro Definitions ---

@ast_template
def safe_division_template(result_var, numerator, denominator, exception_var):
    """AST template for a try/except block for division."""
    try:
        result_var = numerator / denominator
    except ZeroDivisionError as exception_var:
        print("Error: Division by zero!")
        result_var = None

@macro_template
def safe_division_macro_ast(
    result_var: Placeholder[str],
    numerator: Placeholder,
    denominator: Placeholder
):
    """Top-level macro that instantiates the safe_division_template."""
    with AST_ACCUMULATOR_BLOCK():
        exception_var = gensym('e')
        generated_nodes = safe_division_template.apply(
            result_var=result_var,
            numerator=numerator,
            denominator=denominator,
            exception_var=exception_var
        )
        QUASI_QUOTE_BLOCK(generated_nodes)

@ast_template
def main_program_template():
    """
    This template defines the entire logic of our program.
    Instead of writing this as a multi-line string, we define it as a
    Python function and capture its AST.
    """
    e = "This is the user's 'e' variable."

    print("--- Performing safe division (10 / 2) ---")
    safe_division_macro_ast("my_result", 10, 2)
    print(f"Result: {my_result}")
    print(f"User's 'e' variable is unchanged: {e}")

    print("\n--- Performing safe division (10 / 0) ---")
    safe_division_macro_ast("my_result_2", 10, 0)
    print(f"Result: {my_result_2}")
    print(f"User's 'e' variable is unchanged: {e}")


def run_demo():
    """
    Demonstrates the programmatic, AST-first workflow.
    """
    registry = create_isolated_registry("programmatic_demo")
    registry.register_template("safe_division_macro_ast", safe_division_macro_ast)
    
    # The context needs the helper templates.
    context = {
        'safe_division_template': safe_division_template,
        'main_program_template': main_program_template,
    }
    expander = MacroExpander(macro_registry=registry, global_context=context)

    # --- The Programmatic Workflow ---
    
    # 1. Get the initial AST programmatically from the template.
    # The `.template_body` attribute holds the raw AST of the template function's body.
    # We wrap it in an ast.Module as the expander expects a full module.
    initial_ast = ast.Module(body=main_program_template.template_body, type_ignores=[])
    
    print("="*50)
    print("Running Demo: Fully Programmatic (AST-first) Workflow")
    print("="*50)

    # 2. Expand the AST using the new `expand_ast` method.
    expanded_ast, _ = expander.expand_ast(initial_ast)
    
    # 3. Unparse the final AST to a string to show the result.
    expanded_code = ast.unparse(expanded_ast)
    
    print("--- Expanded Code ---")
    print(expanded_code)
    
    print("--- Executing Expanded Code ---")
    # 4. Compile the final AST and execute it.

    # Workaround for a library bug: The expansion process can create invalid
    # line number ranges (end_lineno < lineno). We fix them here before compiling.
    def fix_line_ranges(node):
        for n in ast.walk(node):
            if hasattr(n, 'lineno') and hasattr(n, 'end_lineno') and n.end_lineno is not None:
                if n.end_lineno < n.lineno:
                    n.end_lineno = n.lineno
        return node
    
    fixed_ast = fix_line_ranges(expanded_ast)
    compiled_code = compile(fixed_ast, filename="<ast>", mode="exec")
    exec(compiled_code)


if __name__ == "__main__":
    run_demo()
