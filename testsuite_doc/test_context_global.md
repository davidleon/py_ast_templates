# Test Case Documentation: test_context_global.py

## Purpose

This test file validates the global macro context functionality in the PPTMS (Python Program Transformation Macro System). It specifically focuses on testing the lifecycle, access, and persistence of the global context during macro expansion operations.

## What It Tests

1. **Context cleanup after expansion**:
   - Tests that the global context is properly cleared after macro expansion completes
   - Validates that attempting to access the global context after expansion raises appropriate errors
   - Ensures proper resource cleanup and isolation between expansion operations

2. **Special attribute handling**:
   - Tests that the `MacroContext` properly handles the `_data` attribute
   - Validates that direct access to `_data` works correctly
   - Ensures that setting other attributes goes through the custom `__setattr__` method
   - Tests that `_data` can be set directly when needed

3. **Context access during macro expansion**:
   - Tests that `get_global_macro_context` works properly during macro expansion
   - Validates that the global context is available when needed during expansion
   - Ensures that context access is properly managed throughout the expansion process

4. **Context persistence within expansion**:
   - Tests that the global context persists values set during expansion
   - Validates that values set in the context remain accessible throughout the expansion process
   - Ensures proper handling of both attribute and item access patterns

## Alignment with Macro System Design

This test file aligns with the PPTMS specification in several key ways:

1. **Global Context (`MacroContext`)**:
   - Tests the `MacroContext` class which provides persistent, non-hygienic state across macro expansions
   - Validates the cross-macro communication mechanism described in the specification
   - Ensures proper implementation of the global context accessed via `get_global_macro_context()`

2. **State Management**:
   - Tests the non-hygienic state storage mechanism using `self.property` in macro contexts
   - Validates that the context can accumulate configuration or data that informs the structure or content of AST output
   - Ensures proper isolation between different expansion operations

3. **Correctness Layer**:
   - Tests the proper cleanup and management of global context resources
   - Validates that the context system maintains consistency and prevents interference between expansions
   - Ensures appropriate error handling for invalid context access

4. **Access Mechanisms**:
   - Tests both attribute access (`context.attr`) and item access (`context['key']`) patterns
   - Validates the flexibility of the context API as described in the specification
   - Ensures consistent behavior across different access methods

## Test Cases

### test_global_macro_context_cleared_after_expansion
- Tests that the global context is properly cleared after macro expansion completes
- Validates that attempting to access the global context after expansion raises `RuntimeError`
- Ensures proper resource cleanup and isolation between expansion operations
- Tests the complete lifecycle of the global context during expansion

### test_macro_context_getattr_setattr_special_handling
- Tests that the `MacroContext` properly handles the `_data` attribute
- Validates that direct access to `_data` works correctly
- Ensures that setting other attributes goes through the custom `__setattr__` method
- Tests that `_data` can be set directly when needed

### test_global_macro_context_access_during_macro_expansion
- Tests that `get_global_macro_context` works properly during macro expansion
- Validates that the global context is available when needed during expansion
- Ensures that context access is properly managed throughout the expansion process
- Tests context access by modifying the expander's visit method

### test_global_macro_context_persistence_within_expansion
- Tests that the global context persists values set during expansion
- Validates that values set in the context remain accessible throughout the expansion process
- Ensures proper handling of both attribute and item access patterns
- Tests the expander's own context management capabilities

## Key Features Demonstrated

1. **Context lifecycle management**:
   ```python
   # Save original context
   original_context = _current_macro_context
   
   try:
       # Create a new macro expander
       expander = MacroExpander()
       
       # Initially, global context should be None
       assert _current_macro_context is None
       
       # Expand some code
       expander.expand_macros("")
       
       # After expansion, global context should be cleared
       assert _current_macro_context is None
   finally:
       # Restore original context
       import py_ast_templates.context as context_module
       context_module._current_macro_context = original_context
   ```

2. **Special attribute handling**:
   ```python
   context = MacroContext()
   
   # Test that accessing _data directly works
   assert hasattr(context, '_data')
   assert isinstance(context._data, dict)
   
   # Test that setting other attributes goes through the custom __setattr__
   context.test_attr = "test_value"
   assert context._data['test_attr'] == "test_value"
   assert context.test_attr == "test_value"
   ```

3. **Context access during expansion**:
   ```python
   # Test that we can access the global context during expansion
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
   ```

4. **Context persistence**:
   ```python
   # The expander should still have its own context
   assert expander.macro_context is not None
   
   # We can set values in the expander's context
   expander.macro_context.test_value = "test"
   assert expander.macro_context.test_value == "test"
   
   # Test item access as well
   expander.macro_context['item_key'] = "item_value"
   assert expander.macro_context['item_key'] == "item_value"
   ```

This test file ensures that the global context functionality works correctly, providing persistent, non-hygienic state management as required by the PPTMS specification while maintaining proper isolation and resource cleanup.