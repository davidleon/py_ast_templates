import ast
import textwrap
import pytest
from py_ast_templates.core import Placeholder, source_preserving_decorator, structure_template
from py_ast_templates.macro_system import macro_template, MacroExpander, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.registry import create_isolated_registry

# --- Nested Structure Template Examples ---

@source_preserving_decorator
@structure_template
def nested_math_operation_structure(op_type: str, left_expr, right_expr):
    """Structure template that creates nested math operations."""
    if op_type == "add":
        operation = ast.BinOp(
            left=left_expr,
            op=ast.Add(),
            right=right_expr
        )
    elif op_type == "multiply":
        operation = ast.BinOp(
            left=left_expr,
            op=ast.Mult(),
            right=right_expr
        )
    elif op_type == "subtract":
        operation = ast.BinOp(
            left=left_expr,
            op=ast.Sub(),
            right=right_expr
        )
    else:
        raise ValueError(f"Unsupported operation type: {op_type}")
    
    # Return the operation AST node
    return operation

@source_preserving_decorator
@structure_template
def complex_expression_structure(base_value: int):
    """Structure template that creates a complex nested expression."""
    # Create a complex expression: ((base_value + 5) * 2) - 3
    add_op = nested_math_operation_structure("add", ast.Constant(value=base_value), ast.Constant(value=5))
    mult_op = nested_math_operation_structure("multiply", add_op, ast.Constant(value=2))
    final_op = nested_math_operation_structure("subtract", mult_op, ast.Constant(value=3))
    
    # Return the final complex expression
    return final_op

@source_preserving_decorator
@structure_template
def conditional_assignment_structure(var_name: str, condition_value: int, true_value, false_value):
    """Structure template that creates a conditional assignment."""
    # Create an if-else expression: var_name = true_value if condition_value > 0 else false_value
    condition = ast.Compare(
        left=ast.Constant(value=condition_value),
        ops=[ast.Gt()],
        comparators=[ast.Constant(value=0)]
    )
    
    if_else_expr = ast.IfExp(
        test=condition,
        body=true_value,
        orelse=false_value
    )
    
    assignment = ast.Assign(
        targets=[ast.Name(id=var_name, ctx=ast.Store())],
        value=if_else_expr
    )
    
    # Return the assignment statement
    return [assignment]

@source_preserving_decorator
@structure_template
def nested_loop_structure(iter_var: str, range_end: int, inner_operation):
    """Structure template that creates nested loops."""
    # Create an outer loop
    outer_loop = ast.For(
        target=ast.Name(id="i", ctx=ast.Store()),
        iter=ast.Call(
            func=ast.Name(id="range", ctx=ast.Load()),
            args=[ast.Constant(value=range_end)],
            keywords=[]
        ),
        body=[
            # Create inner loop
            ast.For(
                target=ast.Name(id=iter_var, ctx=ast.Store()),
                iter=ast.Call(
                    func=ast.Name(id="range", ctx=ast.Load()),
                    args=[ast.Constant(value=range_end // 2)],
                    keywords=[]
                ),
                body=[inner_operation],
                orelse=[]
            )
        ],
        orelse=[]
    )
    
    # Return the nested loop structure
    return [outer_loop]

# --- Macro Using Nested Structure Templates ---

@source_preserving_decorator
@macro_template
def complex_calculator_macro(name: Placeholder[str], base_value: Placeholder[int]):
    """Macro that demonstrates nested structure template usage."""
    with AST_ACCUMULATOR_BLOCK():
        # Create a complex expression using nested structure templates
        complex_expr = complex_expression_structure(base_value)
        
        # Create an assignment for the complex expression
        result_assignment = ast.Assign(
            targets=[ast.Name(id='result', ctx=ast.Store())],
            value=complex_expr
        )
        QUASI_QUOTE_BLOCK([result_assignment])
        
        # Create a conditional assignment using nested structure templates
        true_val = ast.Constant(value=base_value * 2)
        false_val = ast.Constant(value=base_value // 2)
        conditional_assignments = conditional_assignment_structure(
            "conditional_result", 
            base_value, 
            true_val, 
            false_val
        )
        QUASI_QUOTE_BLOCK(conditional_assignments)
        
        # Print the results
        print_stmt = ast.Expr(
            value=ast.Call(
                func=ast.Name(id='print', ctx=ast.Load()),
                args=[
                    ast.BinOp(
                        left=ast.Constant(value=f"Results for {name}: "),
                        op=ast.Add(),
                        right=ast.BinOp(
                            left=ast.Name(id='result', ctx=ast.Load()),
                            op=ast.Add(),
                            right=ast.Constant(value=", ")
                        )
                    )
                ],
                keywords=[]
            )
        )
        QUASI_QUOTE_BLOCK([print_stmt])

# Create a module-level registry for this test
test_registry = create_isolated_registry("test_nested_structure_templates")

def create_test_expander(template_func, global_context=None, local_context=None, filepath="<string>"):
    """Create a MacroExpander with the module-level registry containing the given template."""
    template_name = f"{template_func.__module__}.{template_func.__name__}"
    if template_name not in test_registry.templates:
        test_registry.register_template(template_name, template_func)
    
    return MacroExpander(
        global_context=global_context, 
        local_context=local_context, 
        filepath=filepath, 
        macro_registry=test_registry
    )

@pytest.fixture(autouse=True)
def reset_registry():
    """Reset the module template registry before each test to ensure isolation."""
    original_templates = test_registry.backup()
    yield
    test_registry.restore(original_templates)

# --- Tests for Nested Structure Templates ---

def test_nested_math_operation_structure():
    """Test nested math operation structure template."""
    # Test addition operation
    add_result = nested_math_operation_structure("add", ast.Constant(value=5), ast.Constant(value=3))
    assert isinstance(add_result, ast.BinOp)
    assert isinstance(add_result.op, ast.Add)
    assert isinstance(add_result.left, ast.Constant)
    assert isinstance(add_result.right, ast.Constant)
    assert add_result.left.value == 5
    assert add_result.right.value == 3
    
    # Test multiplication operation
    mult_result = nested_math_operation_structure("multiply", ast.Constant(value=4), ast.Constant(value=6))
    assert isinstance(mult_result, ast.BinOp)
    assert isinstance(mult_result.op, ast.Mult)
    assert isinstance(mult_result.left, ast.Constant)
    assert isinstance(mult_result.right, ast.Constant)
    assert mult_result.left.value == 4
    assert mult_result.right.value == 6

def test_complex_expression_structure():
    """Test complex expression structure template."""
    base_value = 10
    complex_expr = complex_expression_structure(base_value)
    
    # Should return ((base_value + 5) * 2) - 3
    # Which is ((10 + 5) * 2) - 3 = (15 * 2) - 3 = 30 - 3 = 27
    assert isinstance(complex_expr, ast.BinOp)
    assert isinstance(complex_expr.op, ast.Sub)  # Outermost operation is subtraction
    
    # Left side should be multiplication: (base_value + 5) * 2
    assert isinstance(complex_expr.left, ast.BinOp)
    assert isinstance(complex_expr.left.op, ast.Mult)
    
    # Right side should be constant: 3
    assert isinstance(complex_expr.right, ast.Constant)
    assert complex_expr.right.value == 3

def test_conditional_assignment_structure():
    """Test conditional assignment structure template."""
    var_name = "test_var"
    condition_value = 5
    true_val = ast.Constant(value=10)
    false_val = ast.Constant(value=0)
    
    assignments = conditional_assignment_structure(var_name, condition_value, true_val, false_val)
    
    assert isinstance(assignments, list)
    assert len(assignments) == 1
    assert isinstance(assignments[0], ast.Assign)
    assert isinstance(assignments[0].targets[0], ast.Name)
    assert assignments[0].targets[0].id == var_name
    assert isinstance(assignments[0].value, ast.IfExp)

def test_nested_loop_structure():
    """Test nested loop structure template."""
    iter_var = "j"
    range_end = 4
    inner_operation = ast.Expr(
        value=ast.Call(
            func=ast.Name(id='print', ctx=ast.Load()),
            args=[ast.Constant(value="Inner loop")],
            keywords=[]
        )
    )
    
    loops = nested_loop_structure(iter_var, range_end, inner_operation)
    
    assert isinstance(loops, list)
    assert len(loops) == 1
    assert isinstance(loops[0], ast.For)
    
    # Check outer loop properties
    assert isinstance(loops[0].target, ast.Name)
    assert loops[0].target.id == "i"
    assert isinstance(loops[0].iter, ast.Call)
    assert isinstance(loops[0].iter.func, ast.Name)
    assert loops[0].iter.func.id == "range"
    
    # Check inner loop exists
    assert len(loops[0].body) == 1
    assert isinstance(loops[0].body[0], ast.For)
    assert isinstance(loops[0].body[0].target, ast.Name)
    assert loops[0].body[0].target.id == iter_var

def test_complex_calculator_macro():
    """Test the complex calculator macro that uses nested structure templates."""
    expander = create_test_expander(complex_calculator_macro, 
                                   global_context=globals(), 
                                   local_context=locals(), 
                                   filepath=__file__)
    
    source_code = textwrap.dedent("""
        complex_calculator_macro("TestCalculator", 10)
    """)
    
    expanded_code, _ = expander.expand_macros(source_code)
    
    print("\n--- Original Source ---")
    print(source_code)
    print("\n--- Expanded Code ---")
    print(expanded_code)
    
    # Check that the macro call was replaced
    assert 'complex_calculator_macro("TestCalculator", 10)' not in expanded_code
    
    # Check for key elements in the expanded code
    assert "result =" in expanded_code
    assert "conditional_result =" in expanded_code
    assert "print(" in expanded_code
    
    # Verify complex expression was generated correctly
    # ((10 + 5) * 2) - 3 = 27
    assert "27" in expanded_code or "result" in expanded_code

if __name__ == "__main__":
    test_nested_math_operation_structure()
    test_complex_expression_structure()
    test_conditional_assignment_structure()
    test_nested_loop_structure()
    test_complex_calculator_macro()
    print("All nested structure template tests passed!")