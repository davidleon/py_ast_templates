
"""
capture_code_demo.py

A demonstration of the correct, source-verified way to use the CAPTURE_CODE 
context manager.
"""

import textwrap
from py_ast_templates import (
    macro_template,
    CAPTURE_CODE,
    AST_ACCUMULATOR_BLOCK,
    MacroExpander,
    QUASI_QUOTE_BLOCK,
)
from py_ast_templates.registry import create_isolated_registry

# --- Macro Definition ---

@macro_template
def capture_code_correct_usage_demo():
    """
    Demonstrates the correct usage of CAPTURE_CODE.

    The only robust way to use CAPTURE_CODE is with the 'as' clause to capture
    the AST into a variable. The nodes must then be added back to the
    macro output via QUASI_QUOTE_BLOCK.
    """
    # Step 1: Capture AST into a variable. This can be done outside an
    # AST_ACCUMULATOR_BLOCK.
    with CAPTURE_CODE() as captured_nodes:
        x = 10
        y = x * 2
        print(f"This code was captured into a variable: x={x}, y={y}")

    # Step 2: Add the list of captured nodes to the final macro output.
    # This step MUST be inside an AST_ACCUMULATOR_BLOCK.
    with AST_ACCUMULATOR_BLOCK():
        QUASI_QUOTE_BLOCK(captured_nodes)


def run_demo():
    """
    Sets up the macro expander and runs the demonstration.
    """
    # Set up a registry and expander
    registry = create_isolated_registry("capture_code_demo")
    registry.register_template("capture_code_correct_usage_demo", capture_code_correct_usage_demo)
    expander = MacroExpander(macro_registry=registry)

    # --- Run the Demo ---
    source_code = textwrap.dedent("""
        capture_code_correct_usage_demo()
    """)
    
    print("="*50)
    print("Running Demo: Correct CAPTURE_CODE Usage")
    print("="*50)
    
    print("--- Source Code ---")
    print(source_code)

    expanded_code, _ = expander.expand_macros(source_code)
    
    print("--- Expanded Code ---")
    print(expanded_code)
    
    print("--- Executing Expanded Code ---")
    exec(expanded_code)


if __name__ == "__main__":
    run_demo()
