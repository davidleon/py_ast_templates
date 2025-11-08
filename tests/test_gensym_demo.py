import ast
import textwrap
import pytest
from py_ast_templates.core import Placeholder, source_preserving_decorator, structure_template, ast_template, source_preserving_decorator
from py_ast_templates.macro_system import macro_template, MacroExpander, gensym, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.registry import create_isolated_registry

# --- Simple AST templates with gensym support ---

@source_preserving_decorator
@ast_template
def simple_assignment_template(var_name, value):
    var_name = value

@source_preserving_decorator
@structure_template
def assignment_structure(var_name, value):
    """Structure template for assignments using gensym."""
    return simple_assignment_template(var_name, value)

@source_preserving_decorator
@macro_template
def gensym_demo(initial_value: Placeholder[int] = 0):
    """Simple macro demonstrating gensym with ast_template."""
    with AST_ACCUMULATOR_BLOCK():
        # Create gensym variables
        temp_var = gensym("temp")
        result_var = gensym("result")
        
        # Create assignments using gensym variables
        temp_assign = assignment_structure(temp_var, initial_value * 2)
        QUASI_QUOTE_BLOCK(temp_assign)
        
        result_assign = assignment_structure(result_var, temp_var)
        QUASI_QUOTE_BLOCK(result_assign)

# Create a module-level registry for this test file
test_registry = create_isolated_registry("test_gensym_demo")

def create_test_expander(template_func, global_context=None, local_context=None, filepath="<string>"):
    """Create a MacroExpander with the module-level registry containing the given template."""
    # Register the template in the module-level registry if not already registered
    template_name = f"{template_func.__module__}.{template_func.__name__}"
    if template_name not in test_registry.templates:
        test_registry.register_template(template_name, template_func)
    
    # Create and return the expander with the module-level registry
    return MacroExpander(
        global_context=global_context, 
        local_context=local_context, 
        filepath=filepath, 
        macro_registry=test_registry
    )

@pytest.fixture(autouse=True)
def reset_registry():
    """Reset the module template registry before each test to ensure isolation."""
    # Store the original templates
    original_templates = test_registry.backup()
    yield
    # Restore the original templates after each test
    test_registry.restore(original_templates)

# --- Test Case ---

def test_gensym_demo():
    """Test gensym with ast_template."""
    expander = create_test_expander(gensym_demo, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Source code that calls the macro
    source_code = textwrap.dedent("""
        gensym_demo(10)
    """)

    # Expand the macro
    expanded_code, _ = expander.expand_macros(source_code)

    print("\n--- Original Source ---")
    print(source_code)
    print("\n--- Expanded Code ---")
    print(expanded_code)

    # Check that gensym variables were properly substituted
    import re
    temp_pattern = r"__temp_[a-f0-9]{8}__"
    result_pattern = r"__result_[a-f0-9]{8}__"
    
    assert re.search(temp_pattern, expanded_code), f"Expected temp gensym variable not found in: {expanded_code}"
    assert re.search(result_pattern, expanded_code), f"Expected result gensym variable not found in: {expanded_code}"
    
    # Check that the macro call was replaced
    assert 'gensym_demo(10)' not in expanded_code

    print("\nGensym demo test passed!")

if __name__ == "__main__":
    test_gensym_demo()