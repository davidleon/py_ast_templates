# Test Documentation: test_registry_improvements.py

## Overview
This test file validates the improved registry system in the PPTMS (Python Program Transformation Macro System). It tests various aspects of the registry including scoping, backup/restore functionality, custom registry usage, and helpful error messages to ensure the system is more intuitive to use.

## Test Components

### Global Template
- `example_macro_template1`: A global macro template defined at module level for tests that expect it to exist, using the `@macro_template` decorator and accepting a `Placeholder[int]` parameter

### Registry Scoping Tests
- `test_registry_scoping`: Tests registry scoping by:
  - Creating a new `TemplateMacroRegistry` instance
  - Adding a template to the new registry
  - Verifying the template exists in the new registry but not in the global registry
  - Demonstrating proper isolation between registries

### Registry Backup/Restore Tests
- `test_registry_backup_restore`: Tests backup and restore functionality by:
  - Creating an isolated registry
  - Adding templates and backing up the registry state
  - Adding more templates and verifying they exist
  - Restoring the backup and verifying only original templates remain
  - Ensuring proper state management

### MacroExpander Integration Tests
- `test_macro_expander_with_custom_registry`: Tests MacroExpander with custom registries by:
  - Creating an isolated registry
  - Defining and registering a macro in the custom registry
  - Creating a MacroExpander with the custom registry
  - Verifying the macro expands correctly

### Registration Tests
- `test_macro_template_registration`: Tests macro template registration by:
  - Creating an isolated registry
  - Defining and registering a macro template with a full name
  - Verifying the template is properly registered with all metadata

### Name Lookup Tests
- `test_simple_name_lookup`: Tests simple name lookup functionality by:
  - Creating an isolated registry
  - Registering a template with a full name
  - Looking up the template by its simple name
  - Verifying the correct template is returned

### Error Handling Tests
- `test_helpful_error_messages`: Tests helpful error messages for missing templates by:
  - Attempting to retrieve non-existent templates
  - Verifying that meaningful error messages are provided
  - Ensuring error messages include relevant information

### Global Registry Tests
- `test_macro_template_registration_global`: Tests that global templates are properly registered using pytest markers
- `test_simple_name_lookup_global`: Tests simple name lookup in the global registry using pytest markers
- `test_helpful_error_messages_global`: Tests helpful error messages in the global registry using pytest markers

## Alignment with PPTMS Specification

This test file aligns with the PPTMS specification in several key ways:

1. **Registry System**:
   - Tests the `TemplateMacroRegistry` class for managing template registrations
   - Validates proper initialization and template storage
   - Ensures templates can be registered, retrieved, and listed
   - Tests both global and isolated registries

2. **Isolated Registries**:
   - Tests the `create_isolated_registry()` function for creating separate registry environments
   - Validates proper isolation between different registry instances
   - Ensures templates are correctly scoped to their respective registries

3. **Macro Template Registration**:
   - Tests the `@macro_template` decorator for function template registration
   - Validates proper registration with full names and simple names
   - Ensures templates are registered with appropriate metadata

4. **Macro Expansion Integration**:
   - Tests that `MacroExpander` can work with custom registries
   - Validates proper macro expansion using templates from specified registries
   - Ensures seamless integration between registries and expansion

5. **Accumulator/Emitter Model**:
   - Uses `AST_ACCUMULATOR_BLOCK()` to enable AST emission
   - Uses `QUASI_QUOTE_BLOCK()` to emit AST nodes to the accumulator
   - Demonstrates the proper pattern for AST emission within accumulator blocks

6. **Error Handling**:
   - Tests proper error messages for missing templates
   - Validates that error messages include available templates
   - Ensures helpful feedback for debugging

## Test Coverage
The test suite provides comprehensive coverage of:

1. **Registry Functionality**:
   - Registry scoping and isolation
   - Template registration and retrieval
   - Full name vs simple name handling
   - State backup and restore

2. **Integration Points**:
   - Registry integration with MacroExpander
   - Template registration through decorators
   - Custom registry usage in expansion

3. **Error Handling**:
   - Missing template error messages
   - Helpful error information with available templates
   - Proper exception types and messages

4. **State Management**:
   - Registry backup functionality
   - Registry restore functionality
   - Proper state preservation and restoration

5. **Lookup Mechanisms**:
   - Simple name lookup by full name
   - Full name registration and simple name retrieval
   - Proper template resolution

This test file ensures the improved registry system functions correctly with proper isolation, state management, and user-friendly error handling.