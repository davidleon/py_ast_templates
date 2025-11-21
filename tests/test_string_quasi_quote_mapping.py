import ast
import inspect
import pytest
from py_ast_templates import macro_template, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.registry import create_isolated_registry

def test_string_quasi_quote_mapping():
    registry = create_isolated_registry("test_string_mapping")
    
    # Define macro
    @macro_template(registry=registry)
    def string_macro():
        with AST_ACCUMULATOR_BLOCK():
            QUASI_QUOTE_BLOCK("x = 1 / 0") # This is the line we want to map to
            
    # Get the line number of the QUASI_QUOTE_BLOCK call
    source_lines, start_line = inspect.getsourcelines(string_macro)
    # Find the line with QUASI_QUOTE_BLOCK
    qqb_relative_line = -1
    for i, line in enumerate(source_lines):
        if 'QUASI_QUOTE_BLOCK("x = 1 / 0")' in line:
            qqb_relative_line = i
            break
            
    assert qqb_relative_line != -1
    expected_line = start_line + qqb_relative_line
    
    # Expand
    expander = MacroExpander(filepath=__file__, macro_registry=registry)
    code, _ = expander.expand_macros("string_macro()")
    
    # Verify source map
    # The generated code is "x = 1 / 0"
    # It should map to expected_line
    
    found = False
    print(f"\nExpected line: {expected_line}")
    print("Source Map:")
    for gen_line, filepath, template_line, macro_name in expander.macro_call_locations:
        print(f"  Gen: {gen_line}, Template: {template_line}, Macro: {macro_name}")
        if template_line == expected_line:
            found = True
            
    assert found, f"Did not find source map entry pointing to line {expected_line}. Map: {expander.macro_call_locations}"

if __name__ == "__main__":
    test_string_quasi_quote_mapping()
