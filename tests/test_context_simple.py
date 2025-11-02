"""
Simple test to verify the global context works during macro expansion.
"""
"""
Simple test to verify the global context works during macro expansion.
"""
import sys
import os
import pytest

from py_ast_templates.context import MacroContext, get_global_macro_context
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.registry import create_isolated_registry, macro_template
from py_ast_templates.quoting import AST_ACCUMULATOR_BLOCK

# Create a module-level registry for this test file
test_registry = create_isolated_registry("test_context_simple")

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


def test_simple_global_context_access():
    """Test simple access to global context during macro expansion."""
    # Save original context
    original_context = None
    import py_ast_templates.context as context_module
    original_context = context_module._current_macro_context
    
    try:
        # Create a very simple macro that just accesses the global context
        @macro_template
        def simple_context_test():
            with AST_ACCUMULATOR_BLOCK():
                # This should work if the global context is properly set
                pass
        
        # Create a macro expander using our test registry
        expander = create_test_expander(simple_context_test)
        
        # Create source code that uses our test macro
        source_code = "simple_context_test()"
        
        # Create a global context that includes our macro
        global_context = {
            'simple_context_test': simple_context_test,
        }
        
        # Expand the code - this should work without errors if the global context
        # is properly available in the macro execution environment
        expanded_code, _ = expander.expand_macros(source_code, global_context)
        
        # After expansion, global context should be cleared
        assert context_module._current_macro_context is None
        
        print("Simple global context access test passed!")
        
    except Exception as e:
        print(f"Error during test: {e}")
        raise


def test_global_context_availability_in_exec_env():
    """Test that get_global_macro_context is available in execution environment."""
    # Save original context
    original_context = None
    import py_ast_templates.context as context_module
    original_context = context_module._current_macro_context
    
    try:
        # Create a macro that tries to access get_global_macro_context
        @macro_template
        def exec_env_test():
            with AST_ACCUMULATOR_BLOCK():
                # Just verify the function exists in the execution environment
                from py_ast_templates.context import get_global_macro_context
                # If we get here without an import error, the function is available
                pass
        
        # Create a macro expander using our test registry
        expander = create_test_expander(exec_env_test)
        
        # Create source code that uses our test macro
        source_code = "exec_env_test()"
        
        # Create a global context that includes our macro
        global_context = {
            'exec_env_test': exec_env_test,
        }
        
        # Expand the code
        expanded_code, _ = expander.expand_macros(source_code, global_context)
        
        # After expansion, global context should be cleared
        assert context_module._current_macro_context is None
        
        print("Execution environment test passed!")
        
    except Exception as e:
        print(f"Error during test: {e}")
        raise


if __name__ == "__main__":
    test_simple_global_context_access()
    test_global_context_availability_in_exec_env()
    print("All simple global context tests passed!")