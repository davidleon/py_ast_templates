
import ast
import textwrap

from py_ast_templates.core import source_preserving_decorator
"""
Comprehensive test for meta-macro system with automatic syntax sugar.

This test demonstrates the "syntax sugar for free" feature where structure template calls
are automatically transformed to QUASI_QUOTE_BLOCK emissions.
"""
import ast
import textwrap
from py_ast_templates import (
    Placeholder, 
    structure_template, 
    macro_template, 
    MacroExpander, 
    QUASI_QUOTE_BLOCK, 
    AST_ACCUMULATOR_BLOCK,
    meta_macro_transform,
    meta_macro_registry
)
from py_ast_templates.registry import create_isolated_registry


# --- Standard Structure Templates ---

@source_preserving_decorator
@structure_template
def print_template(message: str):
    """Standard structure template for print statements."""
    print_ast = ast.Expr(value=ast.Call(
        func=ast.Name(id='print', ctx=ast.Load()),
        args=[ast.Constant(value=str(message))],  # Ensure it's always a string
        keywords=[]
    ))
    return [print_ast]


@source_preserving_decorator
@structure_template
def assign_template(var_name: str, value):
    """Standard structure template for assignments."""
    # Handle different types of values
    if isinstance(value, int):
        value_node = ast.Constant(value=value)
    elif isinstance(value, str):
        value_node = ast.Constant(value=value)
    else:
        # For other types, convert to string
        value_node = ast.Constant(value=str(value))
        
    assign_ast = ast.Assign(
        targets=[ast.Name(id=var_name, ctx=ast.Store())],
        value=value_node
    )
    return [assign_ast]


@source_preserving_decorator
@structure_template
def return_template(value):
    """Standard structure template for return statements."""
    # Handle different types of values
    if isinstance(value, int):
        value_node = ast.Constant(value=value)
    elif isinstance(value, str):
        value_node = ast.Constant(value=value)
    else:
        # For other types, convert to string
        value_node = ast.Constant(value=str(value))
        
    return_ast = ast.Return(
        value=value_node
    )
    return [return_ast]


# --- Manual Approach (Traditional Way) ---

@source_preserving_decorator
@macro_template
def manual_approach(name: Placeholder[str], value: Placeholder[int]):
    """Manual approach - explicit calls and emission."""
    with AST_ACCUMULATOR_BLOCK():
        # Explicit call and emission
        nodes1 = print_template("Hello " + name)
        QUASI_QUOTE_BLOCK(nodes1)
        
        nodes2 = assign_template("result", value * 2)
        QUASI_QUOTE_BLOCK(nodes2)
        
        nodes3 = print_template("Result is " + str(value * 2))
        QUASI_QUOTE_BLOCK(nodes3)


# --- Automatic Approach (New Syntax Sugar) ---

@macro_template(auto_transform=True)
def automatic_approach(name: Placeholder[str], value: Placeholder[int]):
    """Automatic approach - structure template calls are auto-transformed."""
    with AST_ACCUMULATOR_BLOCK():
        # These function calls will be automatically transformed to:
        # nodes = template(...); QUASI_QUOTE_BLOCK(nodes)
        print_template("Hello " + name)
        assign_template("result", value * 2)
        print_template("Result is " + str(value * 2))


# --- More Complex Automatic Approach ---

@macro_template(auto_transform=True)
def complex_automatic_approach(name: Placeholder[str], items: Placeholder[list]):
    """More complex automatic approach with multiple templates."""
    with AST_ACCUMULATOR_BLOCK():
        print_template("Processing " + name)
        
        # Handle each item
        for i, item in enumerate(items):
            assign_template("item_" + str(i), item)
            print_template("Item " + str(i) + ": " + str(item))
        
        # Return the count
        return_template(len(items))


# Create a module-level registry for this test file
test_registry = create_isolated_registry("test_automatic_syntax_sugar")

def create_test_expander(template_func, global_context=None, local_context=None, filepath="<string>"):
    """Create a MacroExpander with the module-level registry containing the given template."""
    # Register the template in the module-level registry if not already registered
    template_name = f"{template_func.__module__}.{template_func.__name__}"
    if template_name not in test_registry.templates:
        test_registry.register_template(template_name, template_func)
    
    # Also register the structure templates that may be used in transformations
    if "print_template" not in test_registry.templates:
        test_registry.register_template("print_template", print_template)
    if "assign_template" not in test_registry.templates:
        test_registry.register_template("assign_template", assign_template)
    if "return_template" not in test_registry.templates:
        test_registry.register_template("return_template", return_template)
    
    # Create and return the expander with the module-level registry
    return MacroExpander(
        global_context=global_context, 
        local_context=local_context, 
        filepath=filepath, 
        macro_registry=test_registry
    )


# --- Test Cases ---

def test_manual_vs_automatic_approach():
    """Test that manual and automatic approaches produce equivalent results."""
    # Create expanders for both approaches
    manual_expander = create_test_expander(manual_approach, global_context=globals(), local_context=locals(), filepath=__file__)
    auto_expander = create_test_expander(automatic_approach, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Source code that calls both macros
    source_code = textwrap.dedent("""
        manual_approach("World", 21)
        automatic_approach("World", 21)
    """)

    # Expand both macros
    manual_expanded, _ = manual_expander.expand_macros(source_code)
    auto_expanded, _ = auto_expander.expand_macros(source_code)

    print("\n--- Manual Approach Expanded ---")
    print(manual_expanded)
    print("\n--- Automatic Approach Expanded ---")
    print(auto_expanded)

    # Both should produce equivalent code
    # Both should contain the same print statements and assignments
    assert "print('Hello World')" in manual_expanded
    assert "result = 42" in manual_expanded
    assert "print('Result is 42')" in manual_expanded
    
    assert "print('Hello World')" in auto_expanded
    assert "result = 42" in auto_expanded
    assert "print('Result is 42')" in auto_expanded
    
    # The expanded code should be equivalent
    # (This is a simplified check - in practice they might have slight formatting differences)
    assert manual_expanded.replace(' ', '').replace('\n', '') == auto_expanded.replace(' ', '').replace('\n', '')

    print("\nManual vs automatic approach test passed!")


def test_automatic_approach_functionality():
    """Test that the automatic approach actually works."""
    expander = create_test_expander(automatic_approach, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Source code that calls the macro
    source_code = textwrap.dedent("""
        automatic_approach("Test", 10)
    """)

    # Expand the macro
    expanded_code, _ = expander.expand_macros(source_code)

    print("\n--- Original Source ---")
    print(source_code)
    print("\n--- Expanded Code ---")
    print(expanded_code)

    # Assertions to check the expanded code
    assert "print('Hello Test')" in expanded_code
    assert "result = 20" in expanded_code  # 10 * 2
    assert "print('Result is 20')" in expanded_code
    assert 'automatic_approach("Test", 10)' not in expanded_code

    print("\nAutomatic approach functionality test passed!")


def test_complex_automatic_approach():
    """Test the more complex automatic approach."""
    expander = create_test_expander(complex_automatic_approach, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Source code that calls the macro
    source_code = textwrap.dedent("""
        complex_automatic_approach("Items", [1, 2, 3])
    """)

    # Expand the macro
    expanded_code, _ = expander.expand_macros(source_code)

    print("\n--- Original Source ---")
    print(source_code)
    print("\n--- Expanded Code ---")
    print(expanded_code)

    # Assertions to check the expanded code
    assert "print('Processing Items')" in expanded_code
    assert "item_0 = 1" in expanded_code
    assert "item_1 = 2" in expanded_code
    assert "item_2 = 3" in expanded_code
    assert "print('Item 0: 1')" in expanded_code
    assert "print('Item 1: 2')" in expanded_code
    assert "print('Item 2: 3')" in expanded_code
    assert "return 3" in expanded_code  # len([1, 2, 3])
    assert 'complex_automatic_approach("Items", [1, 2, 3])' not in expanded_code

    print("\nComplex automatic approach test passed!")


if __name__ == "__main__":
    # Register all templates
    test_registry.register_template("print_template", print_template)
    test_registry.register_template("assign_template", assign_template)
    test_registry.register_template("return_template", return_template)
    test_registry.register_template("manual_approach", manual_approach)
    test_registry.register_template("automatic_approach", automatic_approach)
    test_registry.register_template("complex_automatic_approach", complex_automatic_approach)
    
    test_manual_vs_automatic_approach()
    test_automatic_approach_functionality()
    test_complex_automatic_approach()
    print("\n=== ALL TESTS PASSED ===")
    print("Automatic syntax sugar is working correctly!")