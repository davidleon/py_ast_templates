import ast
import textwrap
import pytest
from py_ast_templates.core import Placeholder, structure_template, ast_template, source_preserving_decorator
from py_ast_templates.macro_system import macro_template, MacroExpander, gensym, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.registry import create_isolated_registry

# --- Demonstration of ast_template functionality ---

@source_preserving_decorator
@ast_template
def simple_print_ast_template(message):
    print(message)

@source_preserving_decorator
@ast_template
def simple_assignment_ast_template():
    result = 20  # Fixed assignment

@source_preserving_decorator
@structure_template
def simple_print_structure(message: str):
    """Structure template that creates a simple print statement using ast_template."""
    # Use the ast_template to capture AST nodes
    ast_nodes = simple_print_ast_template.apply(message=message)
    return ast_nodes

@source_preserving_decorator
@structure_template
def simple_assignment_structure(var_name: str, value):
    """Structure template that creates a simple assignment using manual AST for dynamic names."""
    # For dynamic variable names, we still need manual AST construction
    assign_ast = [
        ast.Assign(
            targets=[ast.Name(id=var_name, ctx=ast.Store)],
            value=ast.Constant(value=value),
            lineno=1,
            col_offset=0
        )
    ]
    return assign_ast

@source_preserving_decorator
@structure_template
def fixed_assignment_structure():
    """Structure template that creates a fixed assignment using ast_template."""
    # Use the ast_template to capture AST nodes
    ast_nodes = simple_assignment_ast_template.apply()
    return ast_nodes

@source_preserving_decorator
@macro_template
def demo_ast_template_builder(name: Placeholder[str], initial_value: Placeholder[int] = 0):
    """New style macro that demonstrates ast_template functionality."""
    with AST_ACCUMULATOR_BLOCK():
        # Use structure templates to generate AST nodes
        welcome_nodes = simple_print_structure(f"Building {name} with initial value {initial_value}")
        QUASI_QUOTE_BLOCK(welcome_nodes)
        
        # Simple assignment using structure template
        assign_nodes = simple_assignment_structure("result", initial_value * 2)
        QUASI_QUOTE_BLOCK(assign_nodes)
        
        # Another print
        final_nodes = simple_print_structure(f"Final result: {initial_value * 2}")
        QUASI_QUOTE_BLOCK(final_nodes)

@source_preserving_decorator
@macro_template
def demo_ast_template_fixed_builder(name: Placeholder[str], initial_value: Placeholder[int] = 0):
    """New style macro that demonstrates ast_template functionality for fixed assignments."""
    with AST_ACCUMULATOR_BLOCK():
        # Use structure templates to generate AST nodes
        welcome_nodes = simple_print_structure(f"Building {name} with initial value {initial_value}")
        QUASI_QUOTE_BLOCK(welcome_nodes)
        
        # Fixed assignment using structure template with ast_template
        assign_nodes = fixed_assignment_structure()
        QUASI_QUOTE_BLOCK(assign_nodes)
        
        # Another print
        final_nodes = simple_print_structure(f"Final result: 20")
        QUASI_QUOTE_BLOCK(final_nodes)

# Create a module-level registry for this test file
test_registry = create_isolated_registry("test_ast_template_demo")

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

def test_ast_template_demo():
    """Test the ast_template functionality."""
    expander = create_test_expander(demo_ast_template_builder, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Source code that calls the macro
    source_code = textwrap.dedent("""
        demo_ast_template_builder("TestBuilder", 10)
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
    assert 'demo_ast_template_builder("TestBuilder", 10)' not in expanded_code

    print("\nAST template demo test passed!")

def test_ast_template_fixed_demo():
    """Test the ast_template functionality with fixed assignments."""
    expander = create_test_expander(demo_ast_template_fixed_builder, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Source code that calls the macro
    source_code = textwrap.dedent("""
        demo_ast_template_fixed_builder("TestBuilder", 10)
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
    assert 'demo_ast_template_fixed_builder("TestBuilder", 10)' not in expanded_code

    print("\nAST template fixed demo test passed!")

if __name__ == "__main__":
    test_ast_template_demo()
    test_ast_template_fixed_demo()