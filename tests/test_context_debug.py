"""
Test to debug the exact timing of global context availability.
"""
import sys
import os
import pytest

from py_ast_templates.context import MacroContext, get_global_macro_context
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.registry import create_isolated_registry, macro_template
from py_ast_templates.quoting import AST_ACCUMULATOR_BLOCK

# Create a module-level registry for this test file
test_registry = create_isolated_registry("test_context_debug")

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


def test_context_availability_debug():
    """Debug test to see exactly when context is available."""
    # Save original context
    original_context = None
    import py_ast_templates.context as context_module
    original_context = context_module._current_macro_context
    
    try:
        # Create a macro that tries to access the global context and reports the result
        @macro_template
        def debug_context_test():
            with AST_ACCUMULATOR_BLOCK():
                # Just return a simple AST node
                acc.append(__import__('ast').parse("debug_result = 'macro_executed'").body[0])
        
        # Create a macro expander using our test registry
        expander = create_test_expander(debug_context_test)
        
        # Create source code that uses our test macro
        source_code = "debug_context_test()"
        
        # Create a global context that includes our macro
        global_context = {
            'debug_context_test': debug_context_test,
            'ast': __import__('ast')  # Make ast available
        }
        
        # Expand the code
        expanded_code, _ = expander.expand_macros(source_code, global_context)
        
        # Check the result
        print("Expanded code:", expanded_code)
        
        # After expansion, global context should be cleared
        assert context_module._current_macro_context is None
        
        print("Debug context test completed!")
        
    except Exception as e:
        print(f"Error during test: {e}")
        import traceback
        traceback.print_exc()
        raise


if __name__ == "__main__":
    test_context_availability_debug()
    print("Debug test completed!")