"""
Comprehensive test suite for the MacroContext and global context functionality.
This test suite covers all aspects of the context module.
"""
import sys
import os


from py_ast_templates.context import MacroContext, get_global_macro_context, _current_macro_context


def test_macro_context_basic_functionality():
    """Test basic MacroContext functionality."""
    # Test initialization
    context = MacroContext()
    assert hasattr(context, '_data')
    assert isinstance(context._data, dict)
    assert len(context._data) == 0
    
    # Test attribute access
    context.test_attr = "test_value"
    assert context.test_attr == "test_value"
    
    # Test item access
    context['test_key'] = "test_value"
    assert context['test_key'] == "test_value"
    
    # Test contains
    assert 'test_key' in context
    assert 'nonexistent' not in context
    
    # Test overwriting
    context.test_attr = "new_value"
    assert context.test_attr == "new_value"
    
    print("Basic MacroContext functionality test passed!")


def test_macro_context_edge_cases():
    """Test edge cases for MacroContext."""
    context = MacroContext()
    
    # Test various data types
    context.int_value = 42
    context.float_value = 3.14
    context.str_value = "test"
    context.bool_value = True
    context.none_value = None
    context.list_value = [1, 2, 3]
    context.dict_value = {"key": "value"}
    
    assert context.int_value == 42
    assert context.float_value == 3.14
    assert context.str_value == "test"
    assert context.bool_value is True
    assert context.none_value is None
    assert context.list_value == [1, 2, 3]
    assert context.dict_value == {"key": "value"}
    
    # Test edge cases
    context.empty_string = ""
    context.zero = 0
    context.empty_list = []
    context.empty_dict = {}
    
    assert context.empty_string == ""
    assert context.zero == 0
    assert context.empty_list == []
    assert context.empty_dict == {}
    
    print("MacroContext edge cases test passed!")


def test_macro_context_error_handling():
    """Test error handling in MacroContext."""
    context = MacroContext()
    
    # Test accessing nonexistent attribute
    try:
        value = context.nonexistent_attr
        assert False, "Should have raised AttributeError"
    except AttributeError:
        pass  # Expected
    
    # Test accessing nonexistent key
    try:
        value = context['nonexistent_key']
        assert False, "Should have raised KeyError"
    except KeyError:
        pass  # Expected
    
    print("MacroContext error handling test passed!")


def test_global_context_not_initialized():
    """Test global context when not initialized."""
    # Save original context
    original_context = _current_macro_context
    
    try:
        # Set context to None to simulate uninitialized state
        import py_ast_templates.context as context_module
        context_module._current_macro_context = None
        
        # Trying to get global context should raise RuntimeError
        try:
            get_global_macro_context()
            assert False, "Should have raised RuntimeError"
        except RuntimeError as e:
            assert "not initialized" in str(e)
        
        print("Global context not initialized test passed!")
        
    finally:
        # Restore original context
        import py_ast_templates.context as context_module
        context_module._current_macro_context = original_context


def test_global_context_isolation():
    """Test that different contexts are properly isolated."""
    context1 = MacroContext()
    context2 = MacroContext()
    
    # Set different values in each context
    context1.shared_key = "value1"
    context2.shared_key = "value2"
    
    # Each context should have its own values
    assert context1.shared_key == "value1"
    assert context2.shared_key == "value2"
    
    # Test mixed access
    context1.attr_value = "attribute_value"
    assert context1.attr_value == "attribute_value"
    assert context1['attr_value'] == "attribute_value"
    
    context1['item_value'] = "item_value"
    assert context1['item_value'] == "item_value"
    assert context1.item_value == "item_value"
    
    print("Global context isolation test passed!")


def test_context_special_attributes():
    """Test special handling of the _data attribute."""
    context = MacroContext()
    
    # Test that accessing _data directly works
    assert hasattr(context, '_data')
    assert isinstance(context._data, dict)
    
    # Test that setting other attributes goes through the custom __setattr__
    context.test_attr = "test_value"
    assert context._data['test_attr'] == "test_value"
    assert context.test_attr == "test_value"
    
    # Test that _data can be set directly
    original_data = context._data
    new_data = {'new': 'value'}
    context._data = new_data
    assert context._data is new_data
    context._data = original_data  # Restore
    
    print("Context special attributes test passed!")


def run_all_tests():
    """Run all context tests."""
    test_macro_context_basic_functionality()
    test_macro_context_edge_cases()
    test_macro_context_error_handling()
    test_global_context_not_initialized()
    test_global_context_isolation()
    test_context_special_attributes()
    print("\nAll comprehensive context tests passed!")


if __name__ == "__main__":
    run_all_tests()