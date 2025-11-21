"""
Pytest-style tests to verify that reported bugs don't regress.
These tests can be run with pytest to ensure the bugs are fixed.
"""
import ast
import pytest
from py_ast_templates import macro_template
from py_ast_templates.quoting import AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK
from py_ast_templates import MacroExpander
from py_ast_templates.registry import create_isolated_registry, registry_context


@macro_template
def buggy_macro():
    """Macro with no parameters - this used to trigger the lineno bug."""
    with AST_ACCUMULATOR_BLOCK():
        decorated_func = __decorated_function__
        
        # Simple transformation
        new_decorator = ast.Attribute(
            value=ast.Name(id='engine', ctx=ast.Load()),
            attr='computation',
            ctx=ast.Load()
        )
        
        decorated_func.decorator_list = [new_decorator]
        decorated_func.lineno = getattr(decorated_func, 'lineno', 1)
        ast.fix_missing_locations(decorated_func)
        
        QUASI_QUOTE_BLOCK(decorated_func)


@macro_template
def simple_macro():
    """A simple macro to test the library."""
    with AST_ACCUMULATOR_BLOCK():
        decorated_func = __decorated_function__
        
        # Transform to use @engine.computation decorator
        new_decorator_value = ast.Name(id='engine', ctx=ast.Load())
        # Copy location from decorated_func to the new Name node
        ast.copy_location(new_decorator_value, decorated_func) 
        
        new_decorator = ast.Attribute(
            value=new_decorator_value,
            attr='computation',
            ctx=ast.Load()
        )
        # Copy location from decorated_func to the new Attribute node
        ast.copy_location(new_decorator, decorated_func) 
        
        decorated_func.decorator_list = [new_decorator]
        decorated_func.lineno = getattr(decorated_func, 'lineno', 1)
        decorated_func.col_offset = getattr(decorated_func, 'col_offset', 0)
        ast.fix_missing_locations(decorated_func)
        
        QUASI_QUOTE_BLOCK(decorated_func)


def test_bug_no_parameters_lineno_attribute():
    """Test for bug where parameterless macros caused AttributeError: 'Call' object has no attribute 'lineno'."""
    # Create registry and test
    registry = create_isolated_registry("bug_test")
    registry.register_template("buggy_macro", buggy_macro)
    expander = MacroExpander(macro_registry=registry)

    # This source code used to trigger the bug
    source_code = """
@buggy_macro
def test_function():
    return 42
"""

    # This should not raise AttributeError: 'Call' object has no attribute 'lineno'
    with registry_context(registry):
        result, _ = expander.expand_macros(source_code)
    
    # Verify that the result contains the expected transformation
    assert 'engine.computation' in result or 'computation' in result


def test_bug_full_macro_name_undefined():
    """Test for bug where 'full_macro_name' was undefined in _expand_decorator_macro function."""
    # Create registry and register the macro
    registry = create_isolated_registry("test")
    registry.register_template("simple_macro", simple_macro)
    expander = MacroExpander(macro_registry=registry)
    
    # Source code with the macro decorator
    source_code = """
@simple_macro
def test_func():
    return 42
"""
    
    # This should not raise NameError: name 'full_macro_name' is not defined
    with registry_context(registry):
        result, _ = expander.expand_macros(source_code)
    
    # Verify that the result contains the expected transformation
    assert 'engine.computation' in result or 'computation' in result


if __name__ == "__main__":
    # This allows running the test directly as well
    test_bug_no_parameters_lineno_attribute()
    test_bug_full_macro_name_undefined()
    print("All bug regression tests passed!")