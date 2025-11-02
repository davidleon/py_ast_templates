# Test Case Documentation: test_context_debug.py

## Purpose

This test file serves as a debug test to examine the exact timing of global context availability during macro expansion in the PPTMS (Python Program Transformation Macro System). It specifically focuses on understanding when the global context is accessible and when it gets cleared during the macro expansion process.

## What It Tests

1. **Context availability timing**:
   - Tests the exact timing of when the global context becomes available during macro expansion
   - Validates when the global context is cleared after macro expansion
   - Examines the lifecycle of the global context during the expansion process

2. **Debug context access**:
   - Creates a macro that attempts to access the global context
   - Validates that the macro can execute successfully within the context
   - Ensures proper context management during macro execution

3. **Registry integration**:
   - Tests the integration of the debug macro with the isolated registry system
   - Validates proper macro registration and expansion using the module-level registry
   - Ensures test isolation through registry reset mechanisms

4. **Error handling and debugging**:
   - Provides comprehensive error handling with detailed traceback information
   - Enables debugging of context-related issues during macro expansion
   - Validates that exceptions are properly reported and handled

## Alignment with Macro System Design

This test file aligns with the PPTMS specification in several key ways:

1. **Global Context (`MacroContext`)**:
   - Tests the timing and availability of the global context accessed via `get_global_macro_context()`
   - Validates the cross-macro communication mechanism described in the specification
   - Ensures proper implementation of the persistent, non-hygienic state management

2. **Registry System**:
   - Uses `create_isolated_registry` to create a module-level registry for test isolation
   - Implements proper registry management with `reset_registry` fixture for test isolation
   - Follows the recommended Module-Level Registry Pattern for complete test isolation

3. **Core Components and Semantics**:
   - Uses `@macro_template` to register functions as macros following the execution layer model
   - Uses `AST_ACCUMULATOR_BLOCK` as part of the accumulator/executor model
   - Demonstrates proper use of the accumulator/executor model where static code in macro scope is discarded

4. **Debugging and Correctness**:
   - Provides debugging tools to understand context availability timing
   - Validates the correctness layer of the macro system
   - Ensures proper context cleanup after macro expansion

## Test Cases

### test_context_availability_debug
- Tests the exact timing of global context availability during macro expansion
- Creates a debug macro that attempts to access the global context
- Validates that the macro can execute successfully within the context
- Ensures proper context management and cleanup during macro execution
- Verifies that the global context is cleared after macro expansion
- Provides comprehensive error handling with detailed traceback information for debugging

## Key Features Demonstrated

1. **Context lifecycle debugging**:
   ```python
   # Save original context
   original_context = None
   import py_ast_templates.context as context_module
   original_context = context_module._current_macro_context
   
   try:
       # Test context availability during macro expansion
       # ...
   finally:
       # Verify context cleanup
       assert context_module._current_macro_context is None
   ```

2. **Debug macro implementation**:
   ```python
   @macro_template
   def debug_context_test():
       with AST_ACCUMULATOR_BLOCK():
           # Just return a simple AST node
           acc.append(__import__('ast').parse("debug_result = 'macro_executed'").body[0])
   ```

3. **Registry integration for debugging**:
   ```python
   # Create a module-level registry for this test file
   test_registry = create_isolated_registry("test_context_debug")
   
   def create_test_expander(template_func, global_context=None, local_context=None, filepath="<string>"):
       # Register the template in the module-level registry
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
   ```

4. **Comprehensive error handling**:
   ```python
   try:
       # Expand the code
       expanded_code, _ = expander.expand_macros(source_code, global_context)
       
       # Check the result
       print("Expanded code:", expanded_code)
   except Exception as e:
       print(f"Error during test: {e}")
       import traceback
       traceback.print_exc()
       raise
   ```

This test file serves as a debugging tool to understand the precise timing of global context availability and cleanup during macro expansion, which is crucial for proper implementation of the PPTMS context management system.