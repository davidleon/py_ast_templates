import ast
import textwrap
import pytest
from py_ast_templates.core import Placeholder, structure_template, ast_template, source_preserving_decorator
from py_ast_templates.macro_system import macro_template, MacroExpander, gensym, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.registry import create_isolated_registry

# --- AST templates with gensym support ---

@source_preserving_decorator
@ast_template
def assignment_template(var_name, value):
    var_name = value  # This will be replaced with the actual variable name

@source_preserving_decorator
@ast_template
def function_template(var_name, value):
    def process():
        var_name = value
        return var_name

@source_preserving_decorator
@structure_template
def assignment_structure(var_name, value):
    """Structure template that creates an assignment using ast_template with gensym support."""
    return assignment_template(var_name, value)

@source_preserving_decorator
@structure_template
def function_structure(var_name, value):
    """Structure template that creates a function with assignment using ast_template with gensym support."""
    return function_template(var_name, value)

@source_preserving_decorator
@macro_template
def gensym_builder(name: Placeholder[str], initial_value: Placeholder[int] = 0):
    """Macro that demonstrates gensym symbol usage."""
    with AST_ACCUMULATOR_BLOCK():
        # Create a gensym variable
        my_var = gensym("myvar")
        
        # Use the gensym variable in an assignment
        assign_nodes = assignment_structure(my_var, initial_value * 2)
        QUASI_QUOTE_BLOCK(assign_nodes)
        
        # Create a function that uses the gensym variable
        func_nodes = function_structure(my_var, initial_value * 3)
        QUASI_QUOTE_BLOCK(func_nodes)
        
        # Print the gensym variable
        print_nodes = assignment_template(f"print({my_var.id})", None)
        QUASI_QUOTE_BLOCK(print_nodes)

# Create a module-level registry for this test file
test_registry = create_isolated_registry("test_gensym_ast_template")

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

def test_gensym_ast_template():
    """Test AST templates with gensym symbol support."""
    expander = create_test_expander(gensym_builder, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Source code that calls the macro
    source_code = textwrap.dedent("""
        gensym_builder("TestBuilder", 10)
    """)

    # Expand the macro
    expanded_code, _ = expander.expand_macros(source_code)

    print("\n--- Original Source ---")
    print(source_code)
    print("\n--- Expanded Code ---")
    print(expanded_code)

    # Check that gensym variables were properly substituted
    # We expect to see a variable name that starts with __myvar_
    import re
    gensym_pattern = r"__myvar_[a-f0-9]{8}__"
    assert re.search(gensym_pattern, expanded_code), f"Expected gensym variable not found in: {expanded_code}"
    
    # Check that an assignment was created
    assert "=" in expanded_code, f"Expected assignment not found in: {expanded_code}"
    
    # Check that the macro call was replaced
    assert 'gensym_builder("TestBuilder", 10)' not in expanded_code

    print("\nGensym AST template test passed!")

if __name__ == "__main__":
    test_gensym_ast_template()