import ast
import textwrap
import pytest
from py_ast_templates.core import Placeholder, source_preserving_decorator, structure_template, ast_template, source_preserving_decorator
from py_ast_templates.macro_system import macro_template, MacroExpander, gensym, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.quoting import quasi_quote_literal
from py_ast_templates.registry import create_isolated_registry

# --- New Style Implementation using new API with minimal AST manipulation ---
@source_preserving_decorator
@ast_template
def simple_print_structure_ast(message: str):
    print(message)

@source_preserving_decorator
@structure_template
def simple_print_structure(message: str):
    """Structure template that creates a simple print statement."""
    # Use ast_template to avoid manual AST construction
    ast_nodes = simple_print_structure_ast.apply(message=message)
    return ast_nodes

@source_preserving_decorator
@ast_template
def simple_assignment(var_name:str, value):
    var_name = value

@source_preserving_decorator
@structure_template
def simple_assignment_structure(var_name: str, value):
    """Structure template that creates a simple assignment."""
    # Use manual AST construction for assignment but keep it minimal
    assign_ast = [
        ast.Assign(
            targets=[ast.Name(id=var_name, ctx=ast.Store)],
            value=ast.Constant(value=value),
            lineno=1,
            col_offset=0
        )
    ]
    
    # Return the assignment AST node (structure templates return AST nodes)
    return assign_ast

@source_preserving_decorator
@macro_template
def simple_builder(name: Placeholder[str], initial_value: Placeholder[int] = 0):
    """New style macro that demonstrates minimal AST manipulation."""
    with AST_ACCUMULATOR_BLOCK():
        # Use structure templates to generate AST nodes without manual construction
        welcome_nodes = simple_print_structure(f"Building {name} with initial value {initial_value}")
        QUASI_QUOTE_BLOCK(welcome_nodes)
        
        # Simple assignment using structure template
        assign_nodes = simple_assignment_structure("result", initial_value * 2)
        QUASI_QUOTE_BLOCK(assign_nodes)
        
        # Another print
        final_nodes = simple_print_structure(f"Final result: {initial_value * 2}")
        QUASI_QUOTE_BLOCK(final_nodes)

# Create a module-level registry for this test file
test_registry = create_isolated_registry("test_minimal_ast_manipulation_new_style")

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

# --- New Style Test Case ---

def test_minimal_ast_manipulation_new_style():
    """Test the new style macro with minimal AST manipulation."""
    expander = create_test_expander(simple_builder, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Source code that calls the macro
    source_code = textwrap.dedent("""
        simple_builder("TestBuilder", 10)
    """)

    # Expand the macro
    expanded_code, _ = expander.expand_macros(source_code)

    print("\n--- Original Source ---")
    print(source_code)
    print("\n--- Expanded Code ---")
    print(expanded_code)

    # Assertions to check the expanded code
    assert "print('Building TestBuilder with initial value 10')" in expanded_code
    assert "result = 20" in expanded_code
    assert "print('Final result: 20')" in expanded_code
    assert 'simple_builder("TestBuilder", 10)' not in expanded_code

    print("\nNew style minimal AST manipulation test passed!")

if __name__ == "__main__":
    test_minimal_ast_manipulation_new_style()