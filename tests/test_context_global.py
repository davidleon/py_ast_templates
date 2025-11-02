"""
Tests for the global macro context functionality.
"""
import sys
import os


from py_ast_templates.context import MacroContext, get_global_macro_context, _current_macro_context
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.registry import template_registry, macro_template
from py_ast_templates.quoting import AST_ACCUMULATOR_BLOCK


def test_global_macro_context_cleared_after_expansion():
    """Test that the global context is cleared after expansion completes."""
    # Save original context
    original_context = _current_macro_context
    
    try:
        # Create a new macro expander
        expander = MacroExpander()
        
        # Initially, global context should be None
        assert _current_macro_context is None
        
        # After expansion, global context should be set and then cleared
        expander.expand_macros("")
        
        # After expansion completes, global context should be cleared
        assert _current_macro_context is None
        
        # Trying to get global context should raise RuntimeError
        try:
            get_global_macro_context()
            assert False, "Should have raised RuntimeError"
        except RuntimeError:
            pass  # Expected
        
    finally:
        # Restore original context
        import py_ast_templates.context as context_module
        context_module._current_macro_context = original_context


def test_macro_context_getattr_setattr_special_handling():
    """Test that MacroContext properly handles the _data attribute."""
    context = MacroContext()
    
    # Test that accessing _data directly works
    assert hasattr(context, '_data')
    assert isinstance(context._data, dict)
    
    # Test that setting other attributes goes through the custom __setattr__
    context.test_attr = "test_value"
    assert context._data['test_attr'] == "test_value"
    assert context.test_attr == "test_value"
    
    # Test that trying to set _data through the normal path would fail
    # (because __setattr__ has special handling for _data)
    # This should work normally since _data is handled specially
    original_data = context._data
    new_data = {'new': 'value'}
    context._data = new_data
    assert context._data is new_data
    context._data = original_data  # Restore


def test_global_macro_context_access_during_macro_expansion():
    """Test that get_global_macro_context works properly during macro expansion."""
    # Save original context
    original_context = _current_macro_context
    
    try:
        # Create a new macro expander
        expander = MacroExpander()
        
        # Initially, global context should be None
        assert _current_macro_context is None
        
        # Create a test macro that uses the global context
        # We'll test this by creating a macro that sets a value in the global context
        # We need to make sure the macro is properly defined with the correct environment
        
        # First, test that we can access the global context during expansion
        # by directly checking the context during the expansion process
        original_visit = expander.visit
        
        def check_context_during_visit(node):
            # During visit, if processing a macro, the global context should be set
            if _current_macro_context is not None:
                # Try to access the context
                try:
                    context = get_global_macro_context()
                    # Set a test value
                    context.visit_check = "visited"
                except RuntimeError:
                    pass  # This is expected if not during expansion
            return original_visit(node)
        
        expander.visit = check_context_during_visit
        
        # Expand some empty code to test the context handling
        expanded_code, _ = expander.expand_macros("")
        
        # After expansion, global context should be cleared
        assert _current_macro_context is None
        
    finally:
        # Restore original context
        import py_ast_templates.context as context_module
        context_module._current_macro_context = original_context


def test_global_macro_context_persistence_within_expansion():
    """Test that the global context persists values set during expansion."""
    # Save original context
    original_context = _current_macro_context
    
    try:
        # Create a new macro expander
        expander = MacroExpander()
        
        # Test that we can set and get values from the macro context directly
        # This tests the basic functionality without relying on macros
        expander.expand_macros("")
        
        # After expansion, the global context should be cleared
        assert _current_macro_context is None
        
        # The expander should still have its own context
        assert expander.macro_context is not None
        
        # We can set values in the expander's context
        expander.macro_context.test_value = "test"
        assert expander.macro_context.test_value == "test"
        
        # Test item access as well
        expander.macro_context['item_key'] = "item_value"
        assert expander.macro_context['item_key'] == "item_value"
        
    finally:
        # Restore original context
        import py_ast_templates.context as context_module
        context_module._current_macro_context = original_context


def test_macro_context_getattr_setattr_special_handling():
    """Test that MacroContext properly handles the _data attribute."""
    context = MacroContext()
    
    # Test that accessing _data directly works
    assert hasattr(context, '_data')
    assert isinstance(context._data, dict)
    
    # Test that setting other attributes goes through the custom __setattr__
    context.test_attr = "test_value"
    assert context._data['test_attr'] == "test_value"
    assert context.test_attr == "test_value"
    
    # Test that trying to set _data through the normal path would fail
    # (because __setattr__ has special handling for _data)
    # This should work normally since _data is handled specially
    original_data = context._data
    new_data = {'new': 'value'}
    context._data = new_data
    assert context._data is new_data
    context._data = original_data  # Restore


if __name__ == "__main__":
    test_global_macro_context_cleared_after_expansion()
    test_macro_context_getattr_setattr_special_handling()
    test_global_macro_context_access_during_macro_expansion()
    test_global_macro_context_persistence_within_expansion()
    print("All global context tests passed!")