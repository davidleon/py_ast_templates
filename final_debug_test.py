#!/usr/bin/env python3
"""
Final test of the improved macro debugging with custom expansion IDs
"""

import sys
import os
import shutil
sys.path.insert(0, os.path.dirname(__file__))

from py_ast_templates import (
    Placeholder,
    macro_template,
    QUASI_QUOTE_BLOCK,
    MacroExpander,
    quasi_quote_literal,
    AST_ACCUMULATOR_BLOCK
)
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

@macro_template
def compiletime_expansion_macro(result: Placeholder[str], OPERATION_TYPE: Placeholder[str]):
    """
    A macro that generates an arithmetic operation at compile time.
    """
    # The AST_ACCUMULATOR_BLOCK is necessary to provide the context
    # for QUASI_QUOTE_BLOCK.
    with AST_ACCUMULATOR_BLOCK():
        # This Python logic runs at compile time.
        if OPERATION_TYPE == "add":
            # The f-string correctly substitutes the 'result' placeholder's value.
            QUASI_QUOTE_BLOCK(f"{result} = a + b")
        elif OPERATION_TYPE == "multiply":
            QUASI_QUOTE_BLOCK(f"{result} = a * b")
        else:
            QUASI_QUOTE_BLOCK(f"{result} = a - b")

@macro_template
def compiletime_expansion_macro2(result: Placeholder[str], OPERATION_TYPE: Placeholder[str]):
    """
    A second macro that generates an arithmetic operation at compile time.
    """
    with AST_ACCUMULATOR_BLOCK():
        if OPERATION_TYPE == "add":
            QUASI_QUOTE_BLOCK(f"{result} = a + b")
        elif OPERATION_TYPE == "multiply":
            QUASI_QUOTE_BLOCK(f"{result} = a * b")
        else:
            QUASI_QUOTE_BLOCK(f"{result} = a - b")
        
def test_custom_expansion_ids():
    """Test custom expansion IDs to demonstrate library features."""
    print("=== Comprehensive Library Ability Test ===")

    # Clean up any existing debug files
    try:
        if os.path.exists("macro_expanded_source"):
            shutil.rmtree("macro_expanded_source")
    except Exception:
        pass

    # Create a registry and register all three macros
    registry = create_isolated_registry("final_test")
    registry.register_template("compiletime_expansion_macro", compiletime_expansion_macro)
    registry.register_template("compiletime_expansion_macro2", compiletime_expansion_macro2)
    registry.register_template("final_test_macro", final_test_macro)

    # Create an expander with the actual file path
    expander = MacroExpander(macro_registry=registry, filepath=__file__)

    # --- Test Part 1: Compile-time assignment macros ---
    print("\n--- Testing Part 1: Compile-Time Assignment Macros ---")
    assignment_test_cases = [
        ("compiletime_expansion_macro", "add", "ASSIGN_ADD_001", "my_result"),
        ("compiletime_expansion_macro", "multiply", "ASSIGN_MUL_002", "my_result"),
        ("compiletime_expansion_macro2", "subtract", "ASSIGN_SUB_003", "my_result2"),
    ]

    for macro_name, operation, exp_id, result_var_name in assignment_test_cases:
        source_code = textwrap.dedent(f"""
            {macro_name}("{result_var_name}", "{operation}")
        """)

        print(f"\n--- {exp_id}: Testing {macro_name} with '{operation}' ---")
        print("Source code:")
        print(source_code)

        global_scope = globals().copy()
        a = 15
        b = 10
        local_scope = locals()
        
        expanded_code, exec_globals, exec_locals = expander.expand_and_execute(
            source_code, global_scope, local_scope, direct_ast_debug=True, expansion_id=exp_id
        )

        print(f"Expanded code:\n{expanded_code}")
        expected_value = 0
        if operation == "add":
            expected_value = 25
        elif operation == "multiply":
            expected_value = 150
        else:  # subtract
            expected_value = 5

        print(f"Checking for variable '{result_var_name}'...")
        assert result_var_name in exec_locals, f"Variable '{result_var_name}' not found"
        actual_value = exec_locals[result_var_name]
        print(f"  Actual value: {actual_value}, Expected value: {expected_value}")
        assert actual_value == expected_value
        print("  Assertion PASSED")

    # --- Test Part 2: Runtime function-generating macro ---
    print("\n--- Testing Part 2: Runtime Function-Generating Macro ---")
    function_test_cases = [
        ("math_addition", "add", "FUNC_ADD_001"),
        ("math_multiplication", "multiply", "FUNC_MUL_002"),
    ]

    for func_name, operation, exp_id in function_test_cases:
        source_code = textwrap.dedent(f"""
            final_test_macro("{func_name}", "{operation}")
        """)
        
        print(f"\n--- {exp_id}: Testing final_test_macro with '{operation}' ---")
        print("Source code:")
        print(source_code)
        
        global_scope = globals().copy()
        local_scope = {}
        
        expanded_code, exec_globals, exec_locals = expander.expand_and_execute(
            source_code, global_scope, local_scope, direct_ast_debug=True, expansion_id=exp_id
        )
        
        print(f"Expanded code:\n{expanded_code}")
        print(f"Checking for function '{func_name}'...")
        assert func_name in exec_locals, f"Function '{func_name}' not found"
        
        generated_func = exec_locals[func_name]
        result = generated_func(15, 10)
        print(f"  {func_name}(15, 10) = {result}")
        
        expected_value = 0
        if operation == "add":
            expected_value = 25
        elif operation == "multiply":
            expected_value = 150
        
        assert result == expected_value
        print("  Assertion PASSED")

    # Show all generated debug files
    print(f"\n=== Generated Debug Files ===")
    debug_files = macro_debugger.list_debug_files()
    print(f"Total files generated: {len(debug_files)}")
    
    for file_path, file_info in debug_files.items():
        if os.path.exists(file_path):
            print(f"  {os.path.basename(file_path)}")
            print(f"    Function: {file_info['function_name']}")
            print(f"    Expansion ID: {file_info['expansion_id']}")
            print(f"    Original: {file_info['original_file']}")
    
    print("\nComprehensive test finished.")


if __name__ == "__main__":
    test_custom_expansion_ids()
