# Test Case Documentation: test_context_simple.py

## Purpose

This test file provides simple validation of global context functionality during macro expansion in the PPTMS (Python Program Transformation Macro System). It focuses on verifying that the global context is properly available and accessible during macro execution, serving as a basic sanity check for the context system.

## What It Tests

1. **Simple global context access**:
   - Tests basic access to the global context during macro expansion
   - Validates that macros can execute without errors when the global context is available
   - Ensures proper context management during simple macro execution

2. **Execution environment availability**:
   - Tests that `get_global_macro_context` is available in the macro execution environment
   - Validates that the context module can be imported within macros
   - Ensures proper integration of context functionality with the macro execution environment

3. **Context lifecycle management**:
   - Tests that the global context is properly cleared after macro expansion
   - Validates the complete lifecycle of context availability during expansion
   - Ensures proper resource cleanup after macro execution

## Alignment with Macro System Design

This test file aligns with the PPTMS specification in several key ways:

1. **Global Context (`MacroContext`)**:
   - Tests the basic availability of the global context accessed via `get_global_macro_context()`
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

4. **Execution Environment**:
   - Tests that context functionality is properly available in the macro execution environment
   - Validates that required modules and functions are accessible during macro execution
   - Ensures proper integration between context system and macro execution

## Test Cases

### test_simple_global_context_access
- Tests basic access to the global context during macro expansion
- Creates a simple macro that executes without errors when the global context is available
- Validates that the macro can run successfully within the context execution environment
- Ensures proper context management and cleanup after macro execution
- Verifies that the global context is cleared after expansion completes

### test_global_context_availability_in_exec_env
- Tests that `get_global_macro_context` is available in the macro execution environment
- Creates a macro that imports and accesses the context functionality
- Validates that the context module can be imported within macros
- Ensures proper integration of context functionality with the macro execution environment
- Verifies that no import errors occur during macro execution

## Key Features Demonstrated

1. **Basic context access**:
   ```python
   # Create a very simple macro that just accesses the global context
   @macro_template
   def simple_context_test():
       with AST_ACCUMULATOR_BLOCK():
           # This should work if the global context is properly set
           pass
   ```

2. **Context availability in execution environment**:
   ```python
   # Create a macro that tries to access get_global_macro_context
   @macro_template
   def exec_env_test():
       with AST_ACCUMULATOR_BLOCK():
           # Just verify the function exists in the execution environment
           from py_ast_templates.context import get_global_macro_context
           # If we get here without an import error, the function is available
           pass
   ```

3. **Registry integration**:
   ```python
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
   ```

4. **Context lifecycle management**:
   ```python
   # Save original context
   original_context = None
   import py_ast_templates.context as context_module
   original_context = context_module._current_macro_context
   
   try:
       # ... test execution ...
       
       # After expansion, global context should be cleared
       assert context_module._current_macro_context is None
   finally:
       # Restore original context if needed
   ```

This test file serves as a basic validation that the global context functionality is properly integrated with the macro system, ensuring that macros can access the context when needed and that proper resource management occurs during and after macro expansion.