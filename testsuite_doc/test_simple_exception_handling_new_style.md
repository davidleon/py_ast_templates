# Test Documentation: test_simple_exception_handling_new_style.py

## Overview
This test file demonstrates a new style exception handling macro in the PPTMS (Python Program Transformation Macro System) using the updated API. It shows how to create a macro that generates try-except blocks with hygienic exception variable names and dynamic handler selection using structure templates.

## Test Components

### Structure Templates
- `exception_handler_structure`: A structure template that creates exception handler body based on choice by:
  - Accepting a handler choice string parameter
  - Generating a hygienic exception variable name using `gensym("e")`
  - Creating different handler bodies based on the choice ("log_and_reraise" or "log_and_return_none")
  - Returning the handler body AST nodes
- `try_catch_structure`: A structure template that creates a try-catch block with the given handler body by:
  - Accepting a user code string and handler body AST nodes
  - Parsing the user code string into AST nodes using `ast.parse()` and `textwrap.dedent()`
  - Generating a hygienic exception variable name using `gensym("e")`
  - Creating a try-except AST node with the user code and handler body
  - Returning the try-except AST node

### Macro Template
- `simple_try_catch`: A new style macro that creates a try-catch block with dynamic handler by:
  - Using `@macro_template` decorator to register as a macro
  - Accepting two parameters using `Placeholder`: `user_code_str` (string) and `handler_choice` (string)
  - Calling structure templates to generate handler body and try-catch structure
  - Using `AST_ACCUMULATOR_BLOCK()` to enable AST emission
  - Using `QUASI_QUOTE_BLOCK()` to emit the constructed AST nodes

### Test Function
- `test_simple_exception_handling_new_style`: Tests the new style exception handling macro by:
  - Creating a macro expander with the module-level registry
  - Creating source code that calls the macro with a print statement and "log_and_return_none" handler choice
  - Expanding the macro and verifying the generated code contains:
    - A try block
    - An except block with a hygienic exception variable name
    - The appropriate log message
    - A return None statement
    - The original body code
    - Replacement of the macro call

### Registry Management
- `test_registry`: An isolated registry created using `create_isolated_registry("test_simple_exception_handling_new_style")`
- `create_test_expander`: Function to create a MacroExpander with the module-level registry
- `reset_registry`: Pytest fixture to ensure registry isolation by backing up and restoring templates

## Alignment with PPTMS Specification

This test file aligns with the PPTMS specification in several key ways:

1. **Structure Templates**:
   - Uses `@structure_template` decorator to define reusable AST generation patterns
   - Shows how structure templates can encapsulate complex AST construction logic
   - Demonstrates parameterized structure templates with different return types

2. **Macro Templates**:
   - Uses `@macro_template` decorator for defining macros that emit AST nodes via the accumulator
   - Shows proper pattern for AST emission within accumulator blocks
   - Demonstrates integration of structure templates with macro templates

3. **Hygiene Implementation**:
   - Uses `gensym("e")` to generate hygienic exception variable names
   - Ensures unique exception variable names to prevent variable capture issues
   - Demonstrates proper hygiene in exception handling contexts

4. **Dynamic Code Generation**:
   - Shows conditional code generation based on macro parameters
   - Demonstrates runtime decision making in macro expansion
   - Validates that macros can generate different structures based on input

5. **Accumulator/Emitter Model**:
   - Uses `AST_ACCUMULATOR_BLOCK()` to enable AST emission
   - Uses `QUASI_QUOTE_BLOCK()` to emit AST nodes to the accumulator
   - Demonstrates the proper pattern for AST emission within accumulator blocks

6. **AST Generation and Manipulation**:
   - Shows construction of Try/Except AST nodes
   - Demonstrates AST parsing with `ast.parse()` and `textwrap.dedent()`
   - Illustrates proper AST context usage and node types

7. **Registry Isolation**:
   - Uses `create_isolated_registry()` to create a module-level registry for test isolation
   - Implements proper registry cleanup with pytest fixtures

## Test Coverage
The test verifies that:
- Structure templates correctly generate exception handler bodies based on choices
- Structure templates correctly generate try-catch blocks with user code and handlers
- The macro correctly integrates structure templates to generate complete exception handling code
- The generated code contains proper try-except structure
- Handler selection works correctly for different choices
- The original macro call is properly replaced
- Exception variable names are hygienic (using gensym pattern)
- Log messages are correctly generated based on handler choice
- Return statements are included for "log_and_return_none" handlers

This test demonstrates the new style API for creating exception handling macros using structure templates to modularize AST generation.