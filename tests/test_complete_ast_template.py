import ast
import textwrap
import pytest
from py_ast_templates.core import Placeholder, structure_template, ast_template, source_preserving_decorator
from py_ast_templates.macro_system import macro_template, MacroExpander, gensym, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.registry import create_isolated_registry

# --- AST templates with full gensym support ---

@source_preserving_decorator
@ast_template
def print_template(message):
    print(message)

@source_preserving_decorator
@ast_template
def assignment_template(var_name, value):
    var_name = value

@source_preserving_decorator
@ast_template
def conditional_template(condition, true_value, false_value):
    if condition:
        result = true_value
    else:
        result = false_value
    return result

@source_preserving_decorator
@ast_template
def function_template(body_value):
    def process_value(input_val):
        result = body_value
        return result

# --- Structure templates using gensym ---

@source_preserving_decorator
@structure_template
def print_structure(message):
    """Structure template for print statements."""
    return print_template(message)

@source_preserving_decorator
@structure_template
def assignment_structure(var_name, value):
    """Structure template for assignments using gensym."""
    return assignment_template(var_name, value)

@source_preserving_decorator
@structure_template
def conditional_structure(condition, true_value, false_value):
    """Structure template for conditionals using gensym."""
    return conditional_template(condition, true_value, false_value)

@source_preserving_decorator
@structure_template
def function_structure(body_value):
    """Structure template for function definitions using gensym."""
    return function_template(body_value)

# --- Macro template demonstrating complete elimination of manual AST construction ---

@source_preserving_decorator
@macro_template
def complete_builder(name: Placeholder[str], threshold: Placeholder[int] = 5):
    """Macro that demonstrates complete elimination of manual AST construction."""
    with AST_ACCUMULATOR_BLOCK():
        # Create gensym variables for hygiene
        temp_var = gensym("temp")
        result_var = gensym("result")
        
        # Print welcome message
        print_nodes = print_structure(f"Building {name} with threshold {threshold}")
        QUASI_QUOTE_BLOCK(print_nodes)
        
        # Create temporary variable assignment
        temp_assign = assignment_structure(temp_var, threshold * 2)
        QUASI_QUOTE_BLOCK(temp_assign)
        
        # Create conditional logic
        cond_nodes = conditional_structure(
            f"{temp_var.id} > 0",  # Condition using gensym variable
            temp_var,              # True value
            0                      # False value
        )
        QUASI_QUOTE_BLOCK(cond_nodes)
        
        # Assign result
        result_assign = assignment_structure(result_var, temp_var)
        QUASI_QUOTE_BLOCK(result_assign)
        
        # Create a function using gensym variables
        func_nodes = function_structure(
            "input_val * 2"        # Body value
        )
        QUASI_QUOTE_BLOCK(func_nodes)
        
        # Final print
        final_print = print_structure(f"Final result stored in {result_var.id}")
        QUASI_QUOTE_BLOCK(final_print)

# Create a module-level registry for this test file
test_registry = create_isolated_registry("test_complete_ast_template")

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

def test_complete_ast_template():
    """Test complete elimination of manual AST construction."""
    expander = create_test_expander(complete_builder, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Source code that calls the macro
    source_code = textwrap.dedent("""
        complete_builder("TestBuilder", 10)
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
    
    # Check for expected constructs
    assert "print('Building TestBuilder with threshold 10')" in expanded_code
    assert " > 0" in expanded_code  # Conditional
    assert "def process_value(input_val):" in expanded_code  # Function definition
    assert "return" in expanded_code  # Return statement
    
    # Check that the macro call was replaced
    assert 'complete_builder("TestBuilder", 10)' not in expanded_code

    print("\nComplete AST template test passed!")

if __name__ == "__main__":
    test_complete_ast_template()