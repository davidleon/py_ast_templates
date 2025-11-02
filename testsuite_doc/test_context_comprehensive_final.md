# Test Case Documentation: test_context_comprehensive_final.py

## Purpose

This test file provides a final comprehensive test suite for the `MacroContext` and global context functionality in the PPTMS (Python Program Transformation Macro System). It covers all aspects of the context module with a focus on validating the complete implementation and ensuring robust behavior across various scenarios.

## What It Tests

1. **Basic `MacroContext` functionality**:
   - Tests proper initialization of the `MacroContext` class
   - Validates attribute access methods (`__setattr__` and `__getattr__`)
   - Ensures item access methods (`__getitem__` and `__setitem__`) work correctly
   - Tests containment checking with `__contains__`
   - Validates attribute overwriting functionality

2. **Edge cases for `MacroContext`**:
   - Tests the context with various data types including integers, floats, strings, booleans, None, lists, and dictionaries
   - Validates behavior with edge cases such as empty strings, zero values, empty lists, and empty dictionaries
   - Ensures proper handling of falsy values

3. **Error handling in `MacroContext`**:
   - Tests proper error handling for accessing nonexistent attributes
   - Validates appropriate exceptions when accessing nonexistent keys
   - Ensures that `AttributeError` and `KeyError` are raised when expected

4. **Global context initialization handling**:
   - Tests behavior when the global context is not initialized
   - Validates that appropriate `RuntimeError` is raised with descriptive messages
   - Ensures proper error handling for uninitialized context access

5. **Context isolation**:
   - Tests that different `MacroContext` instances are properly isolated
   - Validates that instances don't interfere with each other's data
   - Ensures mixed access patterns (attribute and item access) work consistently

6. **Special attribute handling**:
   - Tests special handling of the `_data` attribute
   - Validates that direct access to `_data` works correctly
   - Ensures that setting other attributes goes through the custom `__setattr__` method
   - Tests that `_data` can be set directly when needed

## Alignment with Macro System Design

This test file aligns with the PPTMS specification in several key ways:

1. **Global Context (`MacroContext`)**:
   - Tests the `MacroContext` class which provides persistent, non-hygienic state across macro expansions
   - Validates the cross-macro communication mechanism described in the specification
   - Ensures proper implementation of the global context accessed via `get_global_macro_context()`

2. **State Management**:
   - Tests the non-hygienic state storage mechanism using `self.property` in macro contexts
   - Validates that the context can accumulate configuration or data that informs the structure or content of AST output
   - Ensures proper isolation between different context instances as required for the Logic Layer

3. **Access Mechanisms**:
   - Tests both attribute access (`context.attr`) and item access (`context['key']`) patterns
   - Validates the flexibility of the context API as described in the specification
   - Ensures consistent behavior across different access methods

4. **Error Handling and Robustness**:
   - Tests proper error handling for edge cases and invalid operations
   - Validates that the context system is robust and handles unexpected conditions gracefully
   - Ensures appropriate error messages are provided for debugging

## Test Cases

### test_macro_context_basic_functionality
- Tests the complete basic functionality of the `MacroContext` class
- Validates initialization, attribute access, item access, containment checking, and attribute overwriting
- Ensures all core features work as expected in normal usage scenarios

### test_macro_context_edge_cases
- Tests the context with various data types and edge cases
- Validates behavior with different data types including primitives, collections, and falsy values
- Ensures proper handling of boundary conditions and special values

### test_macro_context_error_handling
- Tests error handling for invalid operations
- Validates that appropriate exceptions are raised for accessing nonexistent attributes and keys
- Ensures proper error messages are provided for debugging

### test_global_context_not_initialized
- Tests behavior when the global context is not initialized
- Validates that appropriate `RuntimeError` is raised with descriptive messages
- Ensures proper error handling for uninitialized context access

### test_global_context_isolation
- Tests that different contexts are properly isolated from each other
- Validates that instances don't interfere with each other's data
- Ensures mixed access patterns work consistently across different instances

### test_context_special_attributes
- Tests special handling of the `_data` attribute
- Validates that direct access to `_data` works correctly
- Ensures that the internal implementation details work as expected

## Key Features Demonstrated

1. **Complete context functionality**:
   ```python
   context = MacroContext()
   # Test attribute access
   context.test_attr = "test_value"
   assert context.test_attr == "test_value"
   
   # Test item access
   context['test_key'] = "test_value"
   assert context['test_key'] == "test_value"
   
   # Test contains
   assert 'test_key' in context
   ```

2. **Data type support**:
   ```python
   context = MacroContext()
   # Test various data types
   context.int_value = 42
   context.float_value = 3.14
   context.str_value = "test"
   context.bool_value = True
   context.none_value = None
   context.list_value = [1, 2, 3]
   context.dict_value = {"key": "value"}
   ```

3. **Error handling**:
   ```python
   context = MacroContext()
   # Test accessing nonexistent attribute
   try:
       value = context.nonexistent_attr
       assert False, "Should have raised AttributeError"
   except AttributeError:
       pass  # Expected
   ```

4. **Global context error handling**:
   ```python
   # Set context to None to simulate uninitialized state
   import py_ast_templates.context as context_module
   context_module._current_macro_context = None
   
   # Trying to get global context should raise RuntimeError
   try:
       get_global_macro_context()
       assert False, "Should have raised RuntimeError"
   except RuntimeError as e:
       assert "not initialized" in str(e)
   ```

5. **Context isolation**:
   ```python
   context1 = MacroContext()
   context2 = MacroContext()
   
   # Set different values in each context
   context1.shared_key = "value1"
   context2.shared_key = "value2"
   
   # Each context should have its own values
   assert context1.shared_key == "value1"
   assert context2.shared_key == "value2"
   ```

This test file provides the final comprehensive validation of the context module, ensuring it correctly handles all aspects of global context management, data access patterns, error conditions, and isolation requirements as specified in the PPTMS specification.