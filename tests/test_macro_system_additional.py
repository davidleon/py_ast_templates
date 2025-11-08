import ast
import textwrap
import pytest
import sys
import os

# Add the parent directory to sys.path


from py_ast_templates.macro_system import MacroExpander, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.registry import create_isolated_registry, TemplateMacroRegistry
from py_ast_templates.core import Placeholder # Keep Placeholder for macro definitions, source_preserving_decorator
from py_ast_templates.hygiene import gensym, UniqueName # Import UniqueName

# Macro definitions (now as regular functions)
def macro_with_pre_accumulator_assignments(value: Placeholder[int]):
    """Macro with pre-accumulator assignments."""
    # Pre-accumulator assignment - this will be evaluated during macro expansion
    # The value parameter will be replaced with the actual value (5 in our test)
    # when the macro system evaluates this expression
    computed_value = value * 2 + 10
    
    with AST_ACCUMULATOR_BLOCK():
        # Use the computed value as a constant
        result_ast = ast.Assign(
            targets=[ast.Name(id='result', ctx=ast.Store())],
            value=ast.Constant(value=computed_value)
        )
        QUASI_QUOTE_BLOCK([result_ast])

def macro_with_invalid_pre_accumulator():
    """Macro with invalid pre-accumulator assignment."""
    # This will cause an error when evaluated because undefined_variable is not defined
    x = undefined_variable  # This should cause a NameError during evaluation
    
    with AST_ACCUMULATOR_BLOCK():
        # Try to use the undefined variable, which should cause an error
        result_ast = ast.Assign(
            targets=[ast.Name(id='result', ctx=ast.Store())],
            value=ast.Constant(value=x)  # This should cause an error when evaluated
        )
        QUASI_QUOTE_BLOCK([result_ast])

# Create a module-level registry for this test file
test_registry = create_isolated_registry("test_macro_system_additional")

def create_test_expander(template_func, global_context=None, local_context=None, filepath="<string>"):
    """Create a MacroExpander with the module-level registry containing the given template."""
    # Register the template in the module-level registry if not already registered and template_func is not None
    if template_func is not None:
        template_name = f"{template_func.__module__}.{template_func.__name__}"
        # Ensure the template is registered with the isolated registry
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

# Test for quasi_quote_literal with 'as' clause
def test_quasi_quote_literal_with_as_clause():
    """Test quasi_quote_literal with 'as' clause."""
    expander = create_test_expander(None, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Create a simple AST node to quote
    test_node = ast.Assign(
        targets=[ast.Name(id='x', ctx=ast.Store())],
        value=ast.Constant(value=42)
    )
    
    # Create a 'with' statement that uses quasi_quote_literal with 'as' clause
    with_node = ast.With(
        items=[
            ast.withitem(
                context_expr=ast.Call(
                    func=ast.Name(id='quasi_quote_literal', ctx=ast.Load()),
                    args=[],
                    keywords=[]
                ),
                optional_vars=ast.Name(id='quoted_nodes', ctx=ast.Store())
            )
        ],
        body=[test_node]
    )
    
    # Process the with statement
    result = expander.visit_With(with_node)
    
    # Should return a list with one assignment node
    assert isinstance(result, list)
    assert len(result) == 1
    assert isinstance(result[0], ast.Assign)
    assert isinstance(result[0].targets[0], ast.Name)
    assert result[0].targets[0].id == 'quoted_nodes'

# Test for quasi_quote_literal with string argument
def test_quasi_quote_literal_with_string_argument():
    """Test quasi_quote_literal with string argument."""
    expander = create_test_expander(None, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Create a simple AST node to quote
    test_node = ast.Assign(
        targets=[ast.Name(id='x', ctx=ast.Store())],
        value=ast.Constant(value=42)
    )
    
    # Create a 'with' statement that uses quasi_quote_literal with string argument
    with_node = ast.With(
        items=[
            ast.withitem(
                context_expr=ast.Call(
                    func=ast.Name(id='quasi_quote_literal', ctx=ast.Load()),
                    args=[ast.Constant(value='quoted_nodes')],
                    keywords=[]
                ),
                optional_vars=None
            )
        ],
        body=[test_node]
    )
    
    # Process the with statement
    result = expander.visit_With(with_node)
    
    # Should return a list with one assignment node
    assert isinstance(result, list)
    assert len(result) == 1
    assert isinstance(result[0], ast.Assign)
    assert isinstance(result[0].targets[0], ast.Name)
    assert result[0].targets[0].id == 'quoted_nodes'

# Test for quasi_quote_literal with invalid usage
def test_quasi_quote_literal_invalid_usage():
    """Test quasi_quote_literal with invalid usage."""
    expander = create_test_expander(None, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Create a simple AST node to quote
    test_node = ast.Assign(
        targets=[ast.Name(id='x', ctx=ast.Store())],
        value=ast.Constant(value=42)
    )
    
    # Create a 'with' statement that uses quasi_quote_literal without proper arguments
    with_node = ast.With(
        items=[
            ast.withitem(
                context_expr=ast.Call(
                    func=ast.Name(id='quasi_quote_literal', ctx=ast.Load()),
                    args=[],
                    keywords=[]
                ),
                optional_vars=None
            )
        ],
        body=[test_node]
    )
    
    # Processing should raise a ValueError
    with pytest.raises(ValueError) as excinfo:
        expander.visit_With(with_node)
    
    assert "quasi_quote_literal must be used with 'as <variable_name>' syntax or a string literal argument for target_var_name" in str(excinfo.value)

# Test macro with pre-accumulator assignments
def test_macro_with_pre_accumulator_assignments():
    """Test macro with pre-accumulator assignments."""
    expander = create_test_expander(macro_with_pre_accumulator_assignments, global_context=globals(), local_context=locals(), filepath=__file__)
    
    source_code = textwrap.dedent("""
        macro_with_pre_accumulator_assignments(5)
    """)
    
    expanded_code, _ = expander.expand_macros(source_code)
    
    # Print the expanded code for debugging
    print("Expanded code:", repr(expanded_code))
    
    # The expanded code should contain an assignment to result with the computed value
    assert 'result = 20' in expanded_code  # We expect some assignment to result (5*2+10 = 20)

# Test macro with invalid pre-accumulator assignments
def test_macro_with_invalid_pre_accumulator():
    """Test macro with invalid pre-accumulator assignments."""
    expander = create_test_expander(macro_with_invalid_pre_accumulator, global_context=globals(), local_context=locals(), filepath=__file__)
    
    source_code = textwrap.dedent("""
        macro_with_invalid_pre_accumulator()
    """)
    
    # This should raise a RuntimeError
    with pytest.raises(RuntimeError) as excinfo:
        expander.expand_macros(source_code)
    
    assert "Error evaluating pre-accumulator assignment" in str(excinfo.value)

# Test _replace_placeholders_in_ast with special names
def test_replace_placeholders_with_special_names():
    """Test _replace_placeholders_in_ast with special names."""
    expander = create_test_expander(None, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Create a node with a special name that should not be replaced
    node = ast.Name(id='ast', ctx=ast.Load())
    
    # Process the node
    result = expander._replace_placeholders_in_ast(node)
    
    # Should return the original node unchanged
    assert result is node

# Test _replace_placeholders_in_ast with complex values
def test_replace_placeholders_with_complex_values():
    """Test _replace_placeholders_in_ast with complex values."""
    expander = create_test_expander(None, global_context=globals(), local_context=locals(), filepath=__file__)
    # Set up exec_globals with a complex value
    expander._current_macro_exec_globals = {'complex_var': [1, 2, 3]}
    
    # Create a node with a complex value
    node = ast.Name(id='complex_var', ctx=ast.Load())
    
    # Process the node
    result = expander._replace_placeholders_in_ast(node)
    
    # Should return the original node unchanged for complex values
    assert result is node

# Test AST_ACCUMULATOR_BLOCK with Name reference
def test_find_accumulator_block_with_name_reference():
    """Test _find_accumulator_block_body with Name reference."""
    expander = create_test_expander(None, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Create a function with AST_ACCUMULATOR_BLOCK as Name reference
    func_def = ast.FunctionDef(
        name='test_func',
        args=ast.arguments(
            posonlyargs=[],
            args=[],
            vararg=None,
            kwonlyargs=[],
            kw_defaults=[],
            kwarg=None,
            defaults=[]
        ),
        body=[
            ast.With(
                items=[
                    ast.withitem(
                        context_expr=ast.Name(id='AST_ACCUMULATOR_BLOCK', ctx=ast.Load()),
                        optional_vars=None
                    )
                ],
                body=[
                    ast.Expr(value=ast.Constant(value='test'))
                ]
            )
        ],
        decorator_list=[]
    )
    
    # This should not raise an exception
    result = expander._find_accumulator_block_body(func_def, 'test_func')
    assert len(result) == 1

# Test AST_ACCUMULATOR_BLOCK with Call reference
def test_find_accumulator_block_with_call_reference():
    """Test _find_accumulator_block_body with Call reference."""
    expander = create_test_expander(None, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Create a function with AST_ACCUMULATOR_BLOCK as Call reference
    func_def = ast.FunctionDef(
        name='test_func',
        args=ast.arguments(
            posonlyargs=[],
            args=[],
            vararg=None,
            kwonlyargs=[],
            kw_defaults=[],
            kwarg=None,
            defaults=[]
        ),
        body=[
            ast.With(
                items=[
                    ast.withitem(
                        context_expr=ast.Call(
                            func=ast.Name(id='AST_ACCUMULATOR_BLOCK', ctx=ast.Load()),
                            args=[],
                            keywords=[]
                        ),
                        optional_vars=None
                    )
                ],
                body=[
                    ast.Expr(value=ast.Constant(value='test'))
                ]
            )
        ],
        decorator_list=[]
    )
    
    # This should not raise an exception
    result = expander._find_accumulator_block_body(func_def, 'test_func')
    assert len(result) == 1

# Test _find_accumulator_block_body with missing accumulator
def test_find_accumulator_block_missing():
    """Test _find_accumulator_block_body with missing accumulator."""
    expander = create_test_expander(None, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Create a function without AST_ACCUMULATOR_BLOCK
    func_def = ast.FunctionDef(
        name='test_func',
        args=ast.arguments(
            posonlyargs=[],
            args=[],
            vararg=None,
            kwonlyargs=[],
            kw_defaults=[],
            kwarg=None,
            defaults=[]
        ),
        body=[
            ast.Expr(value=ast.Constant(value='test'))
        ],
        decorator_list=[]
    )
    
    # This should raise a RuntimeError
    with pytest.raises(RuntimeError) as excinfo:
        expander._find_accumulator_block_body(func_def, 'test_func')
    
    assert "AST_ACCUMULATOR_BLOCK not found in macro 'test_func'" in str(excinfo.value)