import ast
import textwrap
import pytest
from py_ast_templates.core import Placeholder, structure_template, ast_template, source_preserving_decorator
from py_ast_templates.macro_system import macro_template, MacroExpander, gensym, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.registry import create_isolated_registry

# --- Advanced ast_template examples ---

@source_preserving_decorator
@ast_template
def complex_function_template():
    def add_function(x, y):
        sum_result = x + y
        if sum_result > 0:
            print(f"Positive result: {sum_result}")
        else:
            print(f"Non-positive result: {sum_result}")
        return sum_result

@source_preserving_decorator
@ast_template
def try_except_template(func_call):
    try:
        func_call
    except Exception as e:
        print(f"Error occurred: {e}")
        return None

@source_preserving_decorator
@structure_template
def complex_function_structure():
    """Structure template that creates a complex function using ast_template."""
    # Apply the template with specific values
    ast_nodes = complex_function_template.apply()
    return ast_nodes

@source_preserving_decorator
@structure_template
def try_except_structure(call_expr):
    """Structure template that wraps code in try-except using ast_template."""
    # For dynamic expressions, we need to pass the AST node directly
    ast_nodes = try_except_template.apply(func_call=call_expr)
    return ast_nodes

@source_preserving_decorator
@macro_template
def advanced_builder(func_name: Placeholder[str]):
    """Advanced macro demonstrating complex ast_template usage."""
    with AST_ACCUMULATOR_BLOCK():
        # Create a complex function using ast_template
        func_nodes = complex_function_structure()
        QUASI_QUOTE_BLOCK(func_nodes)
        
        # Create a function call
        call_node = ast.Call(
            func=ast.Name(id="add_function", ctx=ast.Load()),
            args=[ast.Constant(value=5), ast.Constant(value=3)],
            keywords=[],
            lineno=1,
            col_offset=0
        )
        
        # Wrap the call in try-except using ast_template
        try_nodes = try_except_structure(call_node)
        QUASI_QUOTE_BLOCK(try_nodes)

# Create a module-level registry for this test file
test_registry = create_isolated_registry("test_advanced_ast_template")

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

def test_advanced_ast_template():
    """Test advanced ast_template functionality."""
    expander = create_test_expander(advanced_builder, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Source code that calls the macro
    source_code = textwrap.dedent("""
        advanced_builder("add_function")
    """)

    # Expand the macro
    expanded_code, _ = expander.expand_macros(source_code)

    print("\n--- Original Source ---")
    print(source_code)
    print("\n--- Expanded Code ---")
    print(expanded_code)

    # Assertions to check the expanded code
    assert "def add_function(x, y):" in expanded_code
    assert "sum_result = x + y" in expanded_code
    assert "if sum_result > 0:" in expanded_code
    assert "print(f'Positive result: {sum_result}')" in expanded_code
    assert "return sum_result" in expanded_code
    assert "try:" in expanded_code
    assert "add_function(5, 3)" in expanded_code
    assert "except Exception as e:" in expanded_code
    assert 'advanced_builder("add_function")' not in expanded_code

    print("\nAdvanced AST template test passed!")

if __name__ == "__main__":
    test_advanced_ast_template()