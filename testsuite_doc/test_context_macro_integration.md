# Test Case Documentation: test_context_macro_integration.py

## Purpose

This test file validates the integration of global context functionality with actual macro expansion in the PPTMS (Python Program Transformation Macro System). It specifically focuses on testing how macros can use the global context during expansion and how contexts are isolated between different expansion operations.

## What It Tests

1. **Global context usage during macro expansion**:
   - Tests that macros can actually use the global context during expansion
   - Validates that macros can read from and write to the global context
   - Ensures proper integration between macro execution and context management

2. **Context isolation between expansions**:
   - Tests that global contexts are properly isolated between different expansions
   - Validates that one expander's context does not affect another expander's context
   - Ensures proper isolation for concurrent or sequential macro expansions

3. **Macro registration and execution**:
   - Tests manual registration of macros with isolated registries
   - Validates that macros can be properly executed with global contexts
   - Ensures proper integration between macro registry and expander systems

4. **Cross-macro communication**:
   - Tests that macros can share state through the global context
   - Validates that shared values can be set and retrieved by different macros
   - Ensures proper coordination between multiple macros in a single expansion

## Alignment with Macro System Design

This test file aligns with the PPTMS specification in several key ways:

1. **Global Context (`MacroContext`)**:
   - Tests the `MacroContext` class which provides persistent, non-hygienic state across macro expansions
   - Validates the cross-macro communication mechanism described in the specification
   - Ensures proper implementation of the global context accessed via `get_global_macro_context()`

2. **Registry System**:
   - Uses `create_isolated_registry` to create isolated registries for test isolation
   - Tests manual registration of macros with the registry system
   - Validates proper integration between registry and expander systems

3. **Core Components and Semantics**:
   - Uses `@macro_template` equivalent functionality through manual function definitions
   - Tests `AST_ACCUMULATOR_BLOCK` and `QUASI_QUOTE_BLOCK` integration
   - Validates proper use of the accumulator/executor model

4. **State Management**:
   - Tests the non-hygienic state storage mechanism for cross-macro communication
   - Validates that the context can accumulate configuration or data that informs the structure or content of AST output
   - Ensures proper isolation between different expansion operations

## Test Cases

### test_global_context_during_actual_macro_expansion
- Tests that macros can actually use the global context during expansion
- Creates macros that increment counters and set/get shared values
- Validates that macros can read from and write to the global context
- Ensures proper integration between macro execution and context management
- Tests cross-macro communication through shared global state
- Verifies that expanded code executes correctly with the expected results

### test_global_context_isolation_between_expansions
- Tests that global contexts are properly isolated between different expansions
- Creates two separate expanders with isolated registries
- Validates that one expander's context does not affect another expander's context
- Ensures proper isolation for concurrent or sequential macro expansions
- Tests that each expander maintains its own independent context state

## Key Features Demonstrated

1. **Global context usage in macros**:
   ```python
   def increment_counter_macro():
       """Macro to increment a counter (placeholder for actual AST)."""
       with AST_ACCUMULATOR_BLOCK():
           # This macro should generate AST that increments a counter
           QUASI_QUOTE_BLOCK([ast.parse("counter = counter + 1").body[0]])
   
   def set_shared_value_macro(value):
       """Macro to set a shared value (placeholder for actual AST)."""
       with AST_ACCUMULATOR_BLOCK():
           # This macro should generate AST that sets a shared value
           QUASI_QUOTE_BLOCK([ast.parse(f"shared_value = {repr(value)}").body[0]])
   ```

2. **Macro registration with isolated registry**:
   ```python
   # Create an isolated registry for this test
   isolated_registry = create_isolated_registry()
   
   # Manually register macros with the isolated registry
   isolated_registry.register_template('increment_counter', increment_counter_macro)
   isolated_registry.register_template('get_counter', get_counter_macro)
   isolated_registry.register_template('set_shared_value', set_shared_value_macro)
   isolated_registry.register_template('get_shared_value', get_shared_value_macro)
   ```

3. **Context usage during expansion**:
   ```python
   # Create a macro expander with the isolated registry
   expander = MacroExpander(macro_registry=isolated_registry)
   
   # Create source code that uses our test macros
   source_code = """
   counter = 0
   increment_counter()
   increment_counter()
   increment_counter()
   get_counter()
   set_shared_value("Hello World")
   get_shared_value()
   """
       
   # Create a global context for the macro execution environment
   global_context = {
       'counter': 0,
       'shared_value': None,
       'ast': ast,
       'increment_counter': increment_counter_macro,
       'get_counter': get_counter_macro,
       'set_shared_value': set_shared_value_macro,
       'get_shared_value': get_shared_value_macro,
   }
   
   # Expand the code
   expanded_code, _ = expander.expand_macros(source_code, global_context=global_context)
   ```

4. **Context isolation between expansions**:
   ```python
   # Create two separate expanders with the isolated registry
   expander1 = MacroExpander(macro_registry=isolated_registry)
   expander2 = MacroExpander(macro_registry=isolated_registry)
   
   # Create global contexts for each expander's execution environment
   global_context1 = {'context_value': None, 'ast': ast}
   global_context2 = {'context_value': None, 'ast': ast}
   
   # Run first expansion
   source1 = """
   set_context_value("first_expander")
   get_context_value()
   """
   expanded1, _ = expander1.expand_macros(source1, global_context=global_context1)
   
   # Run second expansion
   source2 = """
   set_context_value("second_expander")
   get_context_value()
   """
   expanded2, _ = expander2.expand_macros(source2, global_context=global_context2)
   
   # Verify isolation: expander1's context should not be affected by expander2
   assert exec_globals1['context_value'] == "first_expander"
   ```

This test file demonstrates how the global context functionality integrates with actual macro expansion, providing cross-macro communication capabilities while maintaining proper isolation between different expansion operations as required by the PPTMS specification.