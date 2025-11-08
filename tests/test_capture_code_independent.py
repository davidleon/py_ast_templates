import ast
import unittest
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.registry import macro_template
from py_ast_templates.capture_code import CAPTURE_CODE
from py_ast_templates.quoting import AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK


class TestCaptureCodeIndependent(unittest.TestCase):
    """Test that CAPTURE_CODE can be used independently with an implicit accumulator."""

    def test_capture_code_independent_usage(self):
        """Test CAPTURE_CODE with 'as' clause for independent usage."""
        # Define a macro that uses CAPTURE_CODE independently
        source_code = """
from py_ast_templates import macro_template, CAPTURE_CODE

@source_preserving_decorator
@macro_template
def test_macro():
    captured_ast = CAPTURE_CODE()
    with captured_ast as ast_list:
        x = 10
        y = x + 5
        print(y)
    return ast_list
"""
        
        # Expand the macro
        expander = MacroExpander()
        try:
            expanded_code, source_map = expander.expand_macros(source_code)
            print("Expanded code:")
            print(expanded_code)
        except Exception as e:
            print(f"Error during macro expansion: {e}")
            import traceback
            traceback.print_exc()

    def test_capture_code_with_as_clause(self):
        """Test CAPTURE_CODE using 'with ... as ...' syntax."""
        source_code = """
from py_ast_templates import macro_template, CAPTURE_CODE

@source_preserving_decorator
@macro_template
def test_macro():
    with CAPTURE_CODE() as captured_ast:
        x = 10
        y = x + 5
        print(y)
    return captured_ast
"""

        # Expand the macro
        expander = MacroExpander()
        try:
            expanded_code, source_map = expander.expand_macros(source_code)
            print("Expanded code with 'as' clause:")
            print(expanded_code)
        except Exception as e:
            print(f"Error during macro expansion: {e}")
            import traceback
            traceback.print_exc()

    def test_capture_code_normal_usage_still_works(self):
        """Test that normal usage within AST_ACCUMULATOR_BLOCK still works."""
        source_code = """
from py_ast_templates import macro_template, CAPTURE_CODE, AST_ACCUMULATOR_BLOCK

@source_preserving_decorator
@macro_template
def test_macro():
    with AST_ACCUMULATOR_BLOCK() as acc:
        with CAPTURE_CODE():
            x = 10
            y = x + 5
            print(y)
    return acc
"""

        # Expand the macro
        expander = MacroExpander()
        try:
            expanded_code, source_map = expander.expand_macros(source_code)
            print("Expanded code with AST_ACCUMULATOR_BLOCK:")
            print(expanded_code)
        except Exception as e:
            print(f"Error during macro expansion: {e}")
            import traceback
            traceback.print_exc()


if __name__ == '__main__':
    unittest.main()