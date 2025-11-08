import pytest
import ast
import textwrap
from py_ast_templates.core import Placeholder, source_preserving_decorator, structure_template
from py_ast_templates.macro_system import macro_template, macro_template_class, MacroExpander, gensym, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.registry import create_isolated_registry

# --- Simplified structure templates for different operations ---

@source_preserving_decorator
@structure_template
def print_operation_structure(message: str):
    """Structure template for a simple print operation."""
    print_ast = ast.Expr(value=ast.Call(
        func=ast.Name(id='print', ctx=ast.Load()),
        args=[ast.Constant(value=message)],
        keywords=[]
    ))
    return [print_ast]

@source_preserving_decorator
@structure_template
def assignment_operation_structure(var_name: str, value):
    """Structure template for variable assignment."""
    assign_ast = ast.Assign(
        targets=[ast.Name(id=var_name, ctx=ast.Store())],
        value=ast.Constant(value=value)
    )
    return [assign_ast]

# --- Simplified class-based macro using new API ---

@macro_template_class
class SimpleBuilder:
    """Simplified class-based macro that demonstrates the new API."""
    
    def __init__(self, name: str, initial_value: int = 0):
        self.name = name
        self.value = initial_value
        self.operations = []
    
    def add_print(self, message: str):
        """Add a print operation to the macro."""
        self.operations.append(("print", message))
        
    def add_increment(self, amount: int):
        """Add an increment operation to the macro."""
        self.operations.append(("increment", amount))
        
    def add_assignment(self, var_name: str, value):
        """Add an assignment operation to the macro."""
        self.operations.append(("assign", var_name, value))
        
    def build(self):
        """Generate the AST nodes using the new API."""
        nodes = []
        
        # Add a welcome message
        welcome_nodes = print_operation_structure(f"Building {self.name} with initial value {self.value}")
        nodes.extend(welcome_nodes)
        
        # Process all operations
        current_value = self.value
        for operation in self.operations:
            if operation[0] == "print":
                print_nodes = print_operation_structure(operation[1])
                nodes.extend(print_nodes)
            elif operation[0] == "increment":
                current_value += operation[1]
                increment_nodes = print_operation_structure(f"Incrementing by {operation[1]}, new value: {current_value}")
                nodes.extend(increment_nodes)
            elif operation[0] == "assign":
                assign_nodes = assignment_operation_structure(operation[1], operation[2])
                nodes.extend(assign_nodes)
        
        # Add final result
        final_nodes = print_operation_structure(f"Final result for {self.name}: {current_value}")
        nodes.extend(final_nodes)
        
        return nodes

@source_preserving_decorator
@macro_template
def build_simple_macro(name: Placeholder[str], initial_value: Placeholder[int] = 0):
    """Simple macro that creates and uses a class-based macro."""
    with AST_ACCUMULATOR_BLOCK():
        builder = SimpleBuilder(name, initial_value)
        builder.add_print("Starting operations")
        builder.add_increment(5)
        builder.add_increment(3)
        builder.add_print("Operations completed")
        result = builder.build()
        QUASI_QUOTE_BLOCK(result)

# Create a module-level registry for this test file
test_registry = create_isolated_registry("test_simple_builder_simplified")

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

# --- Simplified Test Case ---

def test_simple_builder_macro():
    """Test the simplified class-based macro."""
    expander = create_test_expander(build_simple_macro, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Source code that calls the macro
    source_code = textwrap.dedent("""
        build_simple_macro("TestBuilder", 10)
    """)

    # Expand the macro
    expanded_code, _ = expander.expand_macros(source_code)

    print("\n--- Original Source ---")
    print(source_code)
    print("\n--- Expanded Code ---")
    print(expanded_code)

    # Assertions to check the expanded code
    assert "print('Building TestBuilder with initial value 10')" in expanded_code
    assert "print('Starting operations')" in expanded_code
    assert "print('Incrementing by 5, new value: 15')" in expanded_code
    assert "print('Incrementing by 3, new value: 18')" in expanded_code
    assert "print('Operations completed')" in expanded_code
    assert "print('Final result for TestBuilder: 18')" in expanded_code
    assert 'build_simple_macro("TestBuilder", 10)' not in expanded_code

    print("\nSimplified class macro expansion test passed!")

if __name__ == "__main__":
    test_simple_builder_macro()
