import ast
import textwrap
import pytest
from py_ast_templates.core import Placeholder, structure_template, source_preserving_decorator
from py_ast_templates.macro_system import macro_template, MacroExpander, gensym, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.registry import create_isolated_registry

# --- New Style Implementation demonstrating minimal AST manipulation ---

@source_preserving_decorator
@structure_template
def error_handling_function_structure():
    """Structure template that creates a function with error handling."""
    # Create AST nodes for a function with error handling
    # This is the kind of complex AST construction that structure templates help organize
    
    # Function definition
    func_def = ast.FunctionDef(
        name='safe_divide',
        args=ast.arguments(
            posonlyargs=[],
            args=[
                ast.arg(arg='a', annotation=None),
                ast.arg(arg='b', annotation=None)
            ],
            vararg=None,
            kwonlyargs=[],
            kw_defaults=[],
            kwarg=None,
            defaults=[]
        ),
        body=[
            # Try block
            ast.Try(
                body=[
                    ast.Assign(
                        targets=[ast.Name(id='result', ctx=ast.Store)],
                        value=ast.BinOp(
                            left=ast.Name(id='a', ctx=ast.Load()),
                            op=ast.Div(),
                            right=ast.Name(id='b', ctx=ast.Load())
                        ),
                        lineno=1,
                        col_offset=0
                    ),
                    ast.Return(
                        value=ast.Name(id='result', ctx=ast.Load()),
                        lineno=1,
                        col_offset=0
                    )
                ],
                handlers=[
                    ast.ExceptHandler(
                        type=ast.Name(id='ZeroDivisionError', ctx=ast.Load()),
                        name='e',
                        body=[
                            ast.Expr(
                                value=ast.Call(
                                    func=ast.Name(id='print', ctx=ast.Load()),
                                    args=[ast.BinOp(
                                        left=ast.Constant(value="Error: Cannot divide by zero - "),
                                        op=ast.Add(),
                                        right=ast.Name(id='e', ctx=ast.Load())
                                    )],
                                    keywords=[]
                                ),
                                lineno=1,
                                col_offset=0
                            ),
                            ast.Return(
                                value=ast.Constant(value=None),
                                lineno=1,
                                col_offset=0
                            )
                        ]
                    )
                ],
                orelse=[],
                finalbody=[],
                lineno=1,
                col_offset=0
            )
        ],
        decorator_list=[],
        returns=None,
        lineno=1,
        col_offset=0
    )
    
    # Return the function definition AST
    return [func_def]

@source_preserving_decorator
@structure_template
def simple_statement_structure(message: str, value):
    """Structure template that creates simple statements with minimal AST manipulation."""
    # For simple statements, we still need some AST construction but we can make it cleaner
    
    # Print statement
    print_stmt = ast.Expr(
        value=ast.Call(
            func=ast.Name(id='print', ctx=ast.Load()),
            args=[ast.Constant(value=message)],
            keywords=[]
        ),
        lineno=1,
        col_offset=0
    )
    
    # Assignment statement
    assign_stmt = ast.Assign(
        targets=[ast.Name(id='computed_value', ctx=ast.Store)],
        value=ast.Constant(value=value),
        lineno=1,
        col_offset=0
    )
    
    # Return both statements
    return [print_stmt, assign_stmt]

@source_preserving_decorator
@macro_template
def enhanced_builder(name: Placeholder[str], divisor: Placeholder[int] = 1):
    """New style macro demonstrating the vision of minimal AST manipulation."""
    with AST_ACCUMULATOR_BLOCK():
        # 1. Use structure template for complex function definition
        func_nodes = error_handling_function_structure()
        QUASI_QUOTE_BLOCK(func_nodes)
        
        # 2. Use structure template for simple statements
        stmt_nodes = simple_statement_structure(f"Processing {name} with divisor {divisor}", divisor * 2)
        QUASI_QUOTE_BLOCK(stmt_nodes)
        
        # 3. Simple inline AST construction for specific logic
        # This is unavoidable for dynamic logic that can't be captured with quasi_quote_literal
        result_calc = ast.Assign(
            targets=[ast.Name(id='final_result', ctx=ast.Store)],
            value=ast.BinOp(
                left=ast.Name(id='computed_value', ctx=ast.Load()),
                op=ast.Div(),
                right=ast.Constant(value=divisor if divisor != 0 else 1)
            ),
            lineno=1,
            col_offset=0
        )
        QUASI_QUOTE_BLOCK([result_calc])
        
        # 4. Final print using structure template
        final_nodes = simple_statement_structure(f"Final result for {name}: {{final_result}}", 0)
        QUASI_QUOTE_BLOCK(final_nodes)

# Create a module-level registry for this test file
test_registry = create_isolated_registry("test_vision_aligned_new_style")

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

def test_vision_aligned_new_style():
    """Test the new style macro that aligns with the vision of minimal AST manipulation."""
    expander = create_test_expander(enhanced_builder, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Source code that calls the macro
    source_code = textwrap.dedent("""
        enhanced_builder("TestComponent", 5)
    """)

    # Expand the macro
    expanded_code, _ = expander.expand_macros(source_code)

    print("\n--- Original Source ---")
    print(source_code)
    print("\n--- Expanded Code ---")
    print(expanded_code)

    # Assertions to check the expanded code
    # Check that the function definition was created correctly
    assert "def safe_divide(a, b):" in expanded_code
    assert "try:" in expanded_code
    assert "except ZeroDivisionError as" in expanded_code
    
    # Check simple statements
    assert "print('Processing TestComponent with divisor 5')" in expanded_code
    assert "computed_value = 10" in expanded_code
    assert "final_result = computed_value /" in expanded_code
    assert "print('Final result for TestComponent: {final_result}')" in expanded_code
    
    # Check that the macro call was replaced
    assert 'enhanced_builder("TestComponent", 5)' not in expanded_code

    print("\nVision-aligned new style test passed!")

if __name__ == "__main__":
    test_vision_aligned_new_style()
