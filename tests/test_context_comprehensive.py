"""
Comprehensive tests for the context module to improve coverage to over 90%.
"""
import sys
import os


from py_ast_templates.context import MacroContext, get_global_macro_context, _current_macro_context


def test_macro_context_init():
    """Test MacroContext initialization."""
    context = MacroContext()
    assert hasattr(context, '_data')
    assert isinstance(context._data, dict)
    assert len(context._data) == 0


def test_macro_context_setattr_getattr():
    """Test MacroContext __setattr__ and __getattr__ methods."""
    context = MacroContext()
    
    # Test setting and getting attributes
    context.test_attr = "test_value"
    assert context.test_attr == "test_value"
    
    # Test setting another attribute
    context.another_attr = 42
    assert context.another_attr == 42


def test_macro_context_setattr_getattr_overwrite():
    """Test MacroContext attribute overwrite."""
    context = MacroContext()
    
    # Set initial value
    context.test_attr = "initial_value"
    assert context.test_attr == "initial_value"
    
    # Overwrite value
    context.test_attr = "new_value"
    assert context.test_attr == "new_value"


def test_macro_context_getattr_nonexistent():
    """Test MacroContext __getattr__ with nonexistent attribute."""
    context = MacroContext()
    
    try:
        value = context.nonexistent_attr
        assert False, "Should have raised AttributeError"
    except AttributeError:
        pass


def test_macro_context_contains():
    """Test MacroContext __contains__ method."""
    context = MacroContext()
    
    # Test with nonexistent key
    assert 'test_key' not in context
    
    # Test with existing key
    context.test_key = "test_value"
    assert 'test_key' in context
    
    # Test with another key
    assert 'another_key' not in context


def test_macro_context_getitem_setitem():
    """Test MacroContext __getitem__ and __setitem__ methods."""
    context = MacroContext()
    
    # Test setting and getting items
    context['test_key'] = "test_value"
    assert context['test_key'] == "test_value"
    
    # Test setting another item
    context['another_key'] = 42
    assert context['another_key'] == 42


def test_macro_context_getitem_nonexistent():
    """Test MacroContext __getitem__ with nonexistent key."""
    context = MacroContext()
    
    try:
        value = context['nonexistent_key']
        assert False, "Should have raised KeyError"
    except KeyError:
        pass


def test_macro_context_mixed_access():
    """Test MacroContext with mixed attribute and item access."""
    context = MacroContext()
    
    # Set via attribute access
    context.attr_value = "attribute_value"
    assert context.attr_value == "attribute_value"
    assert context['attr_value'] == "attribute_value"
    
    # Set via item access
    context['item_value'] = "item_value"
    assert context['item_value'] == "item_value"
    assert context.item_value == "item_value"


def test_macro_context_data_types():
    """Test MacroContext with various data types."""
    context = MacroContext()
    
    # Test with different data types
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


def test_macro_context_edge_cases():
    """Test MacroContext with edge cases."""
    context = MacroContext()
    
    # Test with empty string
    context.empty_string = ""
    assert context.empty_string == ""
    
    # Test with zero
    context.zero = 0
    assert context.zero == 0
    
    # Test with empty list
    context.empty_list = []
    assert context.empty_list == []
    
    # Test with empty dict
    context.empty_dict = {}
    assert context.empty_dict == {}


def test_get_global_macro_context_not_initialized():
    """Test get_global_macro_context when not initialized."""
    # Save the current context
    original_context = _current_macro_context
    
    try:
        # Set to None to simulate uninitialized state
        import py_ast_templates.context as context_module
        context_module._current_macro_context = None
        
        try:
            get_global_macro_context()
            assert False, "Should have raised RuntimeError"
        except RuntimeError:
            pass
    finally:
        # Restore the original context
        import py_ast_templates.context as context_module
        context_module._current_macro_context = original_context


def test_macro_context_multiple_instances():
    """Test multiple MacroContext instances."""
    context1 = MacroContext()
    context2 = MacroContext()
    
    # Set different values in each context
    context1.shared_key = "value1"
    context2.shared_key = "value2"
    
    assert context1.shared_key == "value1"
    assert context2.shared_key == "value2"


if __name__ == "__main__":
    test_macro_context_init()
    test_macro_context_setattr_getattr()
    test_macro_context_setattr_getattr_overwrite()
    test_macro_context_getattr_nonexistent()
    test_macro_context_contains()
    test_macro_context_getitem_setitem()
    test_macro_context_getitem_nonexistent()
    test_macro_context_mixed_access()
    test_macro_context_data_types()
    test_macro_context_edge_cases()
    test_get_global_macro_context_not_initialized()
    test_macro_context_multiple_instances()
    print("All comprehensive context tests passed!")