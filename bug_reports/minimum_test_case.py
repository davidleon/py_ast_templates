#!/usr/bin/env python3
"""
Minimum test case to reproduce the macro library bug.
This test should work when the library is fixed.
"""

import ast
from py_ast_templates import macro_template
from py_ast_templates.quoting import AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK
from py_ast_templates import MacroExpander
from py_ast_templates.registry import create_isolated_registry, registry_context


@macro_template  # This is a basic macro template
def simple_macro():
    """A simple macro to test the library."""
    with AST_ACCUMULATOR_BLOCK():
        decorated_func = __decorated_function__
        
        # Transform to use @engine.computation decorator
        # Create the new decorator with location information copied from the original function
        # This helps ast.fix_missing_locations to work correctly.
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


def test_macro_library():
    """Test function to reproduce the bug."""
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
    
    print("Testing macro library with minimum case...")
    print("Macro: @macro_template def simple_macro():")
    print("Usage: @simple_macro in source code")
    
    try:
        with registry_context(registry):
            result, _ = expander.expand_macros(source_code)
        print("SUCCESS: Macro library is working correctly!")
        return True
    except NameError as e:
        if "full_macro_name" in str(e):
            print(f"BUG: {e}")
            print("This occurs in macro_system.py in _expand_decorator_macro function")
            print("The variable 'full_macro_name' is not defined in the function scope")
        else:
            print(f"Different NameError: {e}")
        return False
    except AttributeError as e:
        if "lineno" in str(e):
            print(f"ORIGINAL BUG: {e}")
            print("This was the original bug where Call object didn't have lineno attribute")
        else:
            print(f"Different AttributeError: {e}")
        return False
    except Exception as e:
        print(f"Other error: {type(e).__name__}: {e}")
        return False


if __name__ == "__main__":
    print("Minimum test case for macro library bug")
    print("=" * 50)
    success = test_macro_library()
    print("=" * 50)
    if success:
        print("RESULT: Library is working")
    else:
        print("RESULT: Library has bugs to fix")