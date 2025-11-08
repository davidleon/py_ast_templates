import ast
import textwrap
import pytest
from py_ast_templates.core import Placeholder, source_preserving_decorator, structure_template
from py_ast_templates.macro_system import macro_template, MacroExpander, gensym, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.registry import create_isolated_registry

# --- Vision-Aligned Implementation demonstrating the new API benefits ---

@source_preserving_decorator
@structure_template
def math_operations_structure(op_type: str):
    """Structure template that creates math operations with cleaner organization.
    
    This demonstrates the benefit of @structure_template for organizing reusable
    AST fragments that would otherwise be scattered throughout macro functions.
    """
    if op_type == "addition":
        # Create an expression that adds two numbers
        operation = ast.BinOp(
            left=ast.Name(id='a', ctx=ast.Load()),
            op=ast.Add(),
            right=ast.Name(id='b', ctx=ast.Load())
        )
        result = ast.Assign(
            targets=[ast.Name(id='result', ctx=ast.Store())],
            value=operation
        )
    elif op_type == "multiplication":
        # Create an expression that multiplies two numbers
        operation = ast.BinOp(
            left=ast.Name(id='x', ctx=ast.Load()),
            op=ast.Mult(),
            right=ast.Name(id='y', ctx=ast.Load())
        )
        result = ast.Assign(
            targets=[ast.Name(id='product', ctx=ast.Store())],
            value=operation
        )
    else:
        raise ValueError(f"Unknown operation type: {op_type}")
    
    # Emit the result AST node
    QUASI_QUOTE_BLOCK([result])

@source_preserving_decorator
@structure_template
def logging_statements_structure(message: str):
    """Structure template that creates logging statements.
    
    This demonstrates how @structure_template helps organize common patterns
    that can be reused across different macros.
    """
    # Create a print statement AST
    print_stmt = ast.Expr(
        value=ast.Call(
            func=ast.Name(id='print', ctx=ast.Load()),
            args=[ast.Constant(value=message)],
            keywords=[]
        )
    )
    
    # Create a logging assignment
    log_stmt = ast.Assign(
        targets=[ast.Name(id='log_message', ctx=ast.Store())],
        value=ast.Constant(value=message)
    )
    
    # Emit both statements
    QUASI_QUOTE_BLOCK([print_stmt, log_stmt])

@source_preserving_decorator
@macro_template
def math_processor(component_name: Placeholder[str], operation: Placeholder[str] = "addition"):
    """Vision-aligned macro that demonstrates the benefits of the new API.
    
    This macro shows how the new API provides:
    1. Better organization with @structure_template
    2. Cleaner separation of concerns
    3. Reusable AST fragments
    4. Simplified macro logic
    """
    with AST_ACCUMULATOR_BLOCK():
        # Use structure templates for reusable patterns
        logging_nodes = logging_statements_structure(f"Processing {component_name}")
        QUASI_QUOTE_BLOCK(logging_nodes)
        
        # Use structure templates for operation-specific logic
        operation_nodes = math_operations_structure(operation)
        QUASI_QUOTE_BLOCK(operation_nodes)
        
        # Simple parameter-dependent assignment
        config_assignment = ast.Assign(
            targets=[ast.Name(id='config', ctx=ast.Store())],
            value=ast.Constant(value=component_name)
        )
        QUASI_QUOTE_BLOCK([config_assignment])
        
        # Final status update
        final_logging_nodes = logging_statements_structure(f"Completed {component_name} with {operation}")
        QUASI_QUOTE_BLOCK(final_logging_nodes)

# Create a module-level registry for this test file
test_registry = create_isolated_registry("test_vision_aligned_implementation")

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

# --- Vision-Aligned Test Case ---

def test_vision_aligned_implementation():
    """Test that demonstrates the vision-aligned approach to macro development."""
    expander = create_test_expander(math_processor, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Source code that calls the macro
    source_code = textwrap.dedent("""
        math_processor("Calculator", "addition")
    """)

    # Expand the macro
    expanded_code, _ = expander.expand_macros(source_code)

    print("\n--- Original Source ---")
    print(source_code)
    print("\n--- Expanded Code ---")
    print(expanded_code)

    # Assertions to check the expanded code
    # Check that logging was captured correctly
    assert "print('Processing Calculator')" in expanded_code
    assert "log_message = 'Processing Calculator'" in expanded_code
    
    # Check that the math operation was captured correctly
    assert "result = a + b" in expanded_code
    
    # Check parameter-based assignments
    assert "config = 'Calculator'" in expanded_code
    assert "print('Completed Calculator with addition')" in expanded_code
    
    # Check that the macro call was replaced
    assert 'math_processor("Calculator", "addition")' not in expanded_code

    print("\nVision-aligned implementation test passed!")
    print("\nKey benefits demonstrated:")
    print("1. Used @structure_template to organize reusable AST fragments")
    print("2. Separated concerns between structure templates and macro logic")
    print("3. Created cleaner, more maintainable code organization")
    print("4. Demonstrated the vision of better macro development patterns")

if __name__ == "__main__":
    test_vision_aligned_implementation()