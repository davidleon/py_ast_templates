# Test Registry Context Switching Documentation

## Purpose

This test file validates the automatic context switching functionality of the macro registry system, as specified in the PPTMS specification. It ensures that macros are properly isolated between different registry contexts and that the `registry_context` manager works correctly.

## What it Tests

1. **Automatic Context Switching**: Tests that macros registered in one registry context are automatically available only within that context, demonstrating the automatic context switching feature.

2. **Registry Isolation**: Validates that registries are properly isolated from each other, ensuring that macros registered in one registry are not accessible from another registry context.

3. **Shared Macro Resolution**: Tests that macros with the same name in different registries resolve to their respective implementations based on the current context.

4. **Nested Registry Contexts**: Validates that nested registry context switching works correctly, allowing for temporary context switches within a larger context.

5. **Thread Safety**: Tests that registry context management is thread-local, ensuring thread safety in multi-threaded environments.

## Alignment with Macro System Design

This test aligns with the PPTMS specification in the following ways:

1. **Registry Architecture**: The test validates the core registry architecture with global and isolated registries, ensuring module-level isolation works as specified.

2. **Context Management**: The test demonstrates proper usage of the `registry_context` context manager for automatic registry switching, which is a key feature of the registry system.

3. **Module-Level Isolation**: The test validates the recommended module-level registry pattern where each module/test file defines its own registry for complete isolation.

4. **Thread Safety**: The test ensures that context management is thread-local, which is essential for the registry system to work correctly in multi-threaded environments.

## Key Test Functions

- `test_registry_context_switching`: Tests automatic context switching between different registries.
- `test_registry_isolation`: Validates that registries are properly isolated from each other.
- `test_nested_registry_context`: Tests nested registry context switching functionality.
- `test_registry_context_thread_safety`: Tests thread-local behavior of registry contexts.

## Conformance with Design

This test file conforms with the macro system design by:
1. Using isolated registries for each test module as recommended in the specification
2. Demonstrating proper usage of the `registry_context` context manager
3. Validating registry isolation and automatic context switching features
4. Testing thread safety of the registry system
5. Showing correct error handling when macros are not found in the current context