import ast
import textwrap
import pytest
from py_ast_templates.core import Placeholder, structure_template, ast_template, source_preserving_decorator
from py_ast_templates.macro_system import macro_template, MacroExpander, gensym, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.registry import create_isolated_registry

# --- Simple ast_template examples ---

@source_preserving_decorator
@ast_template
def simple_function_template():
    def calculate(x, y):
        result = x + y
        if result > 0:
            print(f"Positive result: {result}")
        else:
            print(f"Non-positive result: {result}")
        return result

@source_preserving_decorator
@ast_template
def simple_conditional_template(value):
    if value > 0:
        print(f"Positive: {value}")
    else:
        print(f"Non-positive: {value}")

@source_preserving_decorator
@structure_template
def simple_function_structure():
    """Structure template that creates a function using ast_template."""
    ast_nodes = simple_function_template.apply()
    return ast_nodes

@source_preserving_decorator
@structure_template
def simple_conditional_structure(value_expr):
    """Structure template that creates a conditional using ast_template."""
    ast_nodes = simple_conditional_template.apply(value=value_expr)
    return ast_nodes

@source_preserving_decorator
@macro_template
def simple_ast_template_builder(name: Placeholder[str]):
    """Simple macro demonstrating basic ast_template usage."""
    with AST_ACCUMULATOR_BLOCK():
        # Create a function using ast_template
        func_nodes = simple_function_structure()
        QUASI_QUOTE_BLOCK(func_nodes)
        
        # Create a conditional
        cond_nodes = simple_conditional_structure(ast.Constant(value=5))
        QUASI_QUOTE_BLOCK(cond_nodes)

# Create a module-level registry for this test file
test_registry = create_isolated_registry("test_simple_ast_template")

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

def test_simple_ast_template():
    """Test simple ast_template functionality."""
    expander = create_test_expander(simple_ast_template_builder, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Source code that calls the macro
    source_code = textwrap.dedent("""
        simple_ast_template_builder("test")
    """)

    # Expand the macro
    expanded_code, _ = expander.expand_macros(source_code)

    print("\n--- Original Source ---")
    print(source_code)
    print("\n--- Expanded Code ---")
    print(expanded_code)

    # Assertions to check the expanded code
    assert "def calculate(x, y):" in expanded_code
    assert "result = x + y" in expanded_code
    assert "if result > 0:" in expanded_code
    assert "print(f'Positive result: {result}')" in expanded_code
    assert "return result" in expanded_code
    assert "if 5 > 0:" in expanded_code
    assert 'simple_ast_template_builder("test")' not in expanded_code

    print("\nSimple AST template test passed!")

if __name__ == "__main__":
    test_simple_ast_template()