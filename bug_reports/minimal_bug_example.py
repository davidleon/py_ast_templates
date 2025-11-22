#!/usr/bin/env python3
"""
Minimal example to demonstrate the py_ast_templates library bug.
This will fail with: AttributeError: 'Call' object has no attribute 'lineno'
"""

import ast
from py_ast_templates import macro_template
from py_ast_templates.quoting import AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK
from py_ast_templates import MacroExpander
from py_ast_templates.registry import create_isolated_registry, registry_context


# This macro has NO parameters - this triggers the bug in the library
@macro_template
def buggy_macro():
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


# Create registry and test
registry = create_isolated_registry("bug_test")
registry.register_template("buggy_macro", buggy_macro)
expander = MacroExpander(macro_registry=registry)

# This source code will trigger the bug
source_code = """
@buggy_macro
def test_function():
    return 42
"""

print("Running minimal bug example...")
print("Macro definition: @macro_template def buggy_macro():  # <- no parameters")
print("Usage in source:  @buggy_macro  # <- called without parameters")
print()

try:
    with registry_context(registry):
        result, _ = expander.expand_macros(source_code)
    print("SUCCESS: Bug was fixed!")
except AttributeError as e:
    if "'Call' object has no attribute 'lineno'" in str(e):
        print(f"BUG CONFIRMED: {e}")
        print("This error occurs in macro_system.py when processing parameterless macros")
    else:
        print(f"Different error: {e}")
except Exception as e:
    print(f"Other error: {e}")

print()
print("The bug occurs because the library assumes all decorator calls have 'lineno' attribute,")
print("but in the case of parameterless macros, this assumption fails.")