import ast
import textwrap
import pytest
from py_ast_templates.core import Placeholder, source_preserving_decorator, structure_template
from py_ast_templates.macro_system import macro_template, MacroExpander, gensym, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.registry import create_isolated_registry

# --- Simplified structure templates using quasi_quote_literal ---

@source_preserving_decorator
@structure_template
def conditional_block_structure(condition_value: bool, true_message: str, false_message: str):
    """Structure template that creates a conditional block."""
    # Create AST for the conditional block
    conditional_ast = ast.If(
        test=ast.Constant(value=condition_value),
        body=[
            ast.Expr(
                value=ast.Call(
                    func=ast.Name(id='print', ctx=ast.Load()),
                    args=[ast.Constant(value=true_message)],
                    keywords=[]
                )
            )
        ],
        orelse=[
            ast.Expr(
                value=ast.Call(
                    func=ast.Name(id='print', ctx=ast.Load()),
                    args=[ast.Constant(value=false_message)],
                    keywords=[]
                )
            )
        ]
    )
    return [conditional_ast]

@source_preserving_decorator
@structure_template
def loop_block_structure(iterations: int, message: str):
    """Structure template that creates a loop block."""
    # Create AST for the loop
    loop_ast = ast.For(
        target=ast.Name(id='i', ctx=ast.Store()),
        iter=ast.Call(
            func=ast.Name(id='range', ctx=ast.Load()),
            args=[ast.Constant(value=iterations)],
            keywords=[]
        ),
        body=[
            ast.Expr(
                value=ast.Call(
                    func=ast.Name(id='print', ctx=ast.Load()),
                    args=[ast.BinOp(
                        left=ast.Constant(value=message + " iteration "),
                        op=ast.Add(),
                        right=ast.Call(
                            func=ast.Name(id='str', ctx=ast.Load()),
                            args=[ast.Name(id='i', ctx=ast.Load())],
                            keywords=[]
                        )
                    )],
                    keywords=[]
                )
            )
        ],
        orelse=[]
    )
    
    return [loop_ast]

@source_preserving_decorator
@macro_template
def generate_conditional_code(condition: Placeholder[bool], true_msg: Placeholder[str], false_msg: Placeholder[str]):
    """Macro that generates a conditional block using the new API."""
    with AST_ACCUMULATOR_BLOCK():
        cond_nodes = conditional_block_structure(condition, true_msg, false_msg)
        QUASI_QUOTE_BLOCK(cond_nodes)

@source_preserving_decorator
@macro_template
def generate_loop_code(count: Placeholder[int], message: Placeholder[str]):
    """Macro that generates a loop block using the new API."""
    with AST_ACCUMULATOR_BLOCK():
        loop_nodes = loop_block_structure(count, message)
        QUASI_QUOTE_BLOCK(loop_nodes)

# Create a module-level registry for this test file
test_registry = create_isolated_registry("test_conditional_loop_simplified")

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

# --- Simplified Test Cases ---

def test_conditional_macro_simplified():
    """Test the simplified conditional macro."""
    expander = create_test_expander(generate_conditional_code, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Test with True condition
    source_code_true = 'generate_conditional_code(True, "Condition is true", "Condition is false")'
    expanded_code_true, _ = expander.expand_macros(source_code_true)
    
    print("\n--- Conditional True Source ---")
    print(source_code_true)
    print("\n--- Expanded Code (True) ---")
    print(expanded_code_true)
    
    # Test with False condition
    source_code_false = 'generate_conditional_code(False, "Condition is true", "Condition is false")'
    expanded_code_false, _ = expander.expand_macros(source_code_false)
    
    print("\n--- Conditional False Source ---")
    print(source_code_false)
    print("\n--- Expanded Code (False) ---")
    print(expanded_code_false)
    
    # Assertions
    assert "if True:" in expanded_code_true
    assert "print('Condition is true')" in expanded_code_true
    assert "if False:" in expanded_code_false
    assert "print('Condition is false')" in expanded_code_false
    
    print("\nSimplified conditional macro test passed!")

def test_loop_macro_simplified():
    """Test the simplified loop macro."""
    expander = create_test_expander(generate_loop_code, global_context=globals(), local_context=locals(), filepath=__file__)
    
    source_code = 'generate_loop_code(3, "Hello")'
    expanded_code, _ = expander.expand_macros(source_code)
    
    print("\n--- Loop Source ---")
    print(source_code)
    print("\n--- Expanded Code ---")
    print(expanded_code)
    
    # Assertions
    assert "for i in range(3):" in expanded_code
    # The f-string will be converted to a joined string in the AST
    assert "print('Hello iteration ' + str(i))" in expanded_code or "print(f'Hello iteration {i}')" in expanded_code or "print('Hello iteration {i}')" in expanded_code
    
    print("\nSimplified loop macro test passed!")

if __name__ == "__main__":
    test_conditional_macro_simplified()
    test_loop_macro_simplified()