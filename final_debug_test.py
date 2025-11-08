#!/usr/bin/env python3
"""
Final test of the improved macro debugging with custom expansion IDs
"""

import sys
import os
import shutil
sys.path.insert(0, os.path.dirname(__file__))

from py_ast_templates.core import Placeholder
from py_ast_templates.macro_system import macro_template, AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK, MacroExpander
from py_ast_templates.quoting import quasi_quote_literal
from py_ast_templates.registry import create_isolated_registry
from py_ast_templates.debugging_extension import macro_debugger
import ast
import textwrap


@macro_template
def final_test_macro(name: Placeholder[str], operation: Placeholder[str]):
    """Final test macro with custom debugging."""
    with __macro_context__.preserve_line_numbers(), AST_ACCUMULATOR_BLOCK():
        with quasi_quote_literal() as raw_nodes:
            def template_function(a, b):
                """Template function with operation placeholder."""
                if OPERATION_TYPE == "add":
                    result = a + b
                elif OPERATION_TYPE == "multiply":
                    result = a * b
                else:
                    result = a - b
                print(f"Performing {OPERATION_TYPE}: {a} and {b} = {result}")
                return result
        
        nodes = enhance(raw_nodes)
        nodes.rename_function(name)
        nodes.replace_constant_values({"OPERATION_TYPE": f'{operation}'})
        nodes.set_docstring(0, f"Final test function {name} performing {operation}")
        QUASI_QUOTE_BLOCK(nodes)


def test_custom_expansion_ids():
    """Test custom expansion IDs for better organization."""
    print("=== Custom Expansion ID Test ===")
    
    # Clean up any existing debug files
    try:
        if os.path.exists("macro_expanded_source"):
            shutil.rmtree("macro_expanded_source")
    except Exception:
        pass
    
    # Create a registry for our macros
    registry = create_isolated_registry("final_test")
    registry.register_template("test.final_test_macro", final_test_macro)
    
    # Create an expander with the actual file path
    expander = MacroExpander(macro_registry=registry, filepath=__file__)
    
    # Test cases with custom expansion IDs
    test_cases = [
        ("math_addition", "add", "MATH_001"),
        ("math_multiplication", "multiply", "MATH_002"),
        ("math_subtraction", "subtract", "MATH_003"),
    ]
    
    print("Generating expansions with custom IDs...")
    
    for func_name, operation, exp_id in test_cases:
        source_code = textwrap.dedent(f"""
            final_test_macro("{func_name}", "{operation}")
        """)
        
        print(f"\n--- {exp_id}: {operation.capitalize()} Operation ---")
        print("Source code:")
        print(source_code)
        
        # Execute with debug mode and custom expansion ID
        global_scope = globals().copy()
        local_scope = {}
        expanded_code, exec_globals, exec_locals = expander.expand_and_execute(
            source_code, global_scope, local_scope, direct_ast_debug=True, expansion_id=exp_id
        )
        
        # Test the generated function
        if func_name in exec_locals:
            func = exec_locals[func_name]
            print(f"Function debug info:")
            print(f"  Filename: {func.__code__.co_filename}")
            print(f"  First line: {func.__code__.co_firstlineno}")
            
            result = func(15, 25)
            print(f"{func_name}(15, 25) = {result}")
    
    # Show all generated debug files
    print(f"\n=== Generated Debug Files ===")
    debug_files = macro_debugger.list_debug_files()
    print(f"Total files generated: {len(debug_files)}")
    
    for file_path, file_info in debug_files.items():
        print(f"  {os.path.basename(file_path)}")
        print(f"    Function: {file_info['function_name']}")
        print(f"    Expansion ID: {file_info['expansion_id']}")
        print(f"    Original: {file_info['original_file']}")
    
    # Show directory structure
    print(f"\n=== Directory Structure ===")
    if os.path.exists("macro_expanded_source"):
        files = sorted(os.listdir("macro_expanded_source"))
        for file in files:
            print(f"  macro_expanded_source/{file}")
    
    print("\nCustom expansion IDs provide meaningful organization for generated source files.")


if __name__ == "__main__":
    test_custom_expansion_ids()