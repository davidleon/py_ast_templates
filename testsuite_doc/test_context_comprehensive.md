# Test Case Documentation: test_context_comprehensive.py

## Purpose

This test file provides comprehensive tests for the context module in the PPTMS (Python Program Transformation Macro System) with the goal of achieving over 90% code coverage. It thoroughly validates all aspects of the `MacroContext` class and related functions, including edge cases, error handling, and various data access patterns.

## What It Tests

1. **`MacroContext` initialization**:
   - Tests proper initialization of the `MacroContext` class
   - Validates that the internal data structure is correctly initialized
   - Ensures the context starts with an empty state

2. **Attribute access methods**:
   - Tests the `__setattr__` and `__getattr__` methods for attribute access
   - Validates proper setting and getting of attributes
   - Ensures correct handling of attribute overwrites
   - Tests behavior with nonexistent attributes

3. **Item access methods**:
   - Tests the `__getitem__` and `__setitem__` methods for item access
   - Validates proper setting and getting of items using dictionary-style access
   - Ensures correct handling of nonexistent keys

4. **Containment checking**:
   - Tests the `__contains__` method for checking if keys exist in the context
   - Validates behavior with both existing and nonexistent keys

5. **Mixed access patterns**:
   - Tests the integration between attribute and item access methods
   - Validates that both access patterns work consistently with the same underlying data

6. **Data type support**:
   - Tests the context with various data types including integers, floats, strings, booleans, None, lists, and dictionaries
   - Ensures proper handling of different data types

7. **Edge cases**:
   - Tests the context with edge cases such as empty strings, zero values, empty lists, and empty dictionaries
   - Validates correct behavior with falsy values

8. **Error handling**:
   - Tests proper error handling for nonexistent attributes and keys
   - Validates that appropriate exceptions are raised when expected
   - Tests the `get_global_macro_context` function when not initialized

9. **Multiple instances**:
   - Tests multiple `MacroContext` instances to ensure proper isolation
   - Validates that instances don't interfere with each other

## Alignment with Macro System Design

This test file aligns with the PPTMS specification in several key ways:

1. **Global Context (`MacroContext`)**:
   - Tests the `MacroContext` class which provides persistent, non-hygienic state across macro expansions
   - Validates the cross-macro communication mechanism described in the specification
   - Ensures proper implementation of the global context accessed via `get_global_macro_context()`

2. **State Management**:
   - Tests the non-hygienic state storage mechanism using `self.property` in macro contexts
   - Validates that the context can accumulate configuration or data that informs the structure or content of AST output
   - Ensures proper isolation between different context instances

3. **Access Mechanisms**:
   - Tests both attribute access (`context.attr`) and item access (`context['key']`) patterns
   - Validates the flexibility of the context API as described in the specification
   - Ensures consistent behavior across different access methods

## Test Cases

### test_macro_context_init
- Tests the initialization of the `MacroContext` class
- Validates that the internal `_data` dictionary is properly initialized
- Ensures the context starts with an empty state

### test_macro_context_setattr_getattr
- Tests the `__setattr__` and `__getattr__` methods for attribute access
- Validates proper setting and getting of attributes
- Ensures that attributes can be accessed using dot notation

### test_macro_context_setattr_getattr_overwrite
- Tests attribute overwrite functionality
- Validates that existing attributes can be properly updated
- Ensures that the new values replace the old ones correctly

### test_macro_context_getattr_nonexistent
- Tests behavior when accessing nonexistent attributes
- Validates that appropriate `AttributeError` is raised
- Ensures proper error handling for invalid attribute access

### test_macro_context_contains
- Tests the `__contains__` method for checking key existence
- Validates behavior with both existing and nonexistent keys
- Ensures correct implementation of the containment check

### test_macro_context_getitem_setitem
- Tests the `__getitem__` and `__setitem__` methods for item access
- Validates proper setting and getting of items using dictionary-style access
- Ensures that items can be accessed using bracket notation

### test_macro_context_getitem_nonexistent
- Tests behavior when accessing nonexistent keys
- Validates that appropriate `KeyError` is raised
- Ensures proper error handling for invalid key access

### test_macro_context_mixed_access
- Tests integration between attribute and item access methods
- Validates that both access patterns work with the same underlying data
- Ensures consistency between different access methods

### test_macro_context_data_types
- Tests the context with various data types
- Validates proper handling of integers, floats, strings, booleans, None, lists, and dictionaries
- Ensures that all common data types are supported correctly

### test_macro_context_edge_cases
- Tests the context with edge cases
- Validates correct behavior with empty strings, zero values, empty lists, and empty dictionaries
- Ensures proper handling of falsy values

### test_get_global_macro_context_not_initialized
- Tests the `get_global_macro_context` function when not initialized
- Validates that appropriate `RuntimeError` is raised
- Ensures proper error handling for uninitialized context access

### test_macro_context_multiple_instances
- Tests multiple `MacroContext` instances
- Validates that instances are properly isolated from each other
- Ensures that different contexts can maintain separate state

## Key Features Demonstrated

1. **Basic context usage**:
   ```python
   context = MacroContext()
   context.test_attr = "test_value"
   assert context.test_attr == "test_value"
   ```

2. **Mixed access patterns**:
   ```python
   context = MacroContext()
   # Set via attribute access
   context.attr_value = "attribute_value"
   # Access via item access
   assert context['attr_value'] == "attribute_value"
   ```

3. **Data type support**:
   ```python
   context = MacroContext()
   context.int_value = 42
   context.float_value = 3.14
   context.str_value = "test"
   context.list_value = [1, 2, 3]
   context.dict_value = {"key": "value"}
   ```

4. **Error handling**:
   ```python
   context = MacroContext()
   try:
       value = context.nonexistent_attr
       assert False, "Should have raised AttributeError"
   except AttributeError:
       pass
   ```

5. **Global context access**:
   ```python
   # Test get_global_macro_context when not initialized
   import py_ast_templates.context as context_module
   context_module._current_macro_context = None
   
   try:
       get_global_macro_context()
       assert False, "Should have raised RuntimeError"
   except RuntimeError:
       pass
   ```

This test file provides comprehensive validation of the context module, ensuring it correctly handles various access patterns, data types, edge cases, and error conditions while achieving high code coverage as intended.