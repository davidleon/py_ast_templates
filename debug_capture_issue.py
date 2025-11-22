#!/usr/bin/env python3
"""
Debug script to identify the exact issue with capture code in the tutorial.
"""
import ast
import textwrap
from py_ast_templates import macro_template, CAPTURE_CODE, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.macro_system import MacroExpander

@macro_template
def debug_capture_macro():
    """
    Debug macro similar to the tutorial example.
    """
    with AST_ACCUMULATOR_BLOCK():
        # CAPTURE_CODE automatically captures the AST of the statements inside the block
        with CAPTURE_CODE(auto_capture=True):
            print("--- Start of captured block ---")
            value = 10

if __name__ == "__main__":
    print("--- Debugging 'debug_capture_macro' ---")
    
    macro_call_source = textwrap.dedent("""
    debug_capture_macro()
    """)
    
    expander = MacroExpander(global_context=globals(), filepath="debug_capture_issue.py")
    try:
        expanded_code, _ = expander.expand_macros(macro_call_source)
        print("SUCCESS: Expanded code without error")
        print(expanded_code)
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()