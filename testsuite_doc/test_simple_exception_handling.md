# Test Documentation: test_simple_exception_handling.py

## Overview
This test file demonstrates a simple exception handling macro in the PPTMS (Python Program Transformation Macro System). It shows how to create a macro that generates try-except blocks with hygienic exception variable names and dynamic handler selection.

## Test Components

### Macro Template
- `simple_try_catch`: A macro that generates try-except blocks with the following features:
  - Uses `@macro_template` decorator to register as a macro
  - Accepts two parameters: `body_ast` (the code to wrap in try) and `handler_choice_ast` (AST for handler selection)
  - Generates a hygienic exception variable name using `gensym("e")`
  - Uses `AST_ACCUMULATOR_BLOCK()` to enable AST emission
  - Evaluates the handler choice AST node using `_evaluate_ast_node`
  - Dynamically chooses handler body based on the handler choice ("log_and_reraise" or "log_and_return_none")
  - Constructs a try-except AST node with the body and selected handler
  - Uses `QUASI_QUOTE_BLOCK()` to emit the constructed AST node

### Test Function
- `test_simple_exception_handling`: Tests the exception handling macro by:
  - Creating a macro expander with the module-level registry
  - Creating source code that calls the macro with a print statement and "log_and_reraise" handler choice
  - Expanding the macro and verifying the generated code contains:
    - A try block
    - An except block with a hygienic exception variable name
    - The appropriate log message
    - A raise statement
    - The original body code
    - Replacement of the macro call

### Registry Management
- `test_registry`: An isolated registry created using `create_isolated_registry("test_simple_exception_handling")`
- `create_test_expander`: Function to create a MacroExpander with the module-level registry
- `reset_registry`: Pytest fixture to ensure registry isolation by backing up and restoring templates

## Alignment with PPTMS Specification

This test file aligns with the PPTMS specification in several key ways:

1. **Macro Templates**:
   - Uses `@macro_template` decorator for defining macros that emit AST nodes via the accumulator
   - Shows proper pattern for AST emission within accumulator blocks
   - Demonstrates AST manipulation for code generation

2. **Hygiene Implementation**:
   - Uses `gensym("e")` to generate hygienic exception variable names
   - Ensures unique exception variable names to prevent variable capture issues
   - Demonstrates proper hygiene in exception handling contexts

3. **Dynamic Code Generation**:
   - Shows conditional code generation based on macro parameters
   - Demonstrates runtime decision making in macro expansion
   - Validates that macros can generate different structures based on input

4. **Accumulator/Emitter Model**:
   - Uses `AST_ACCUMULATOR_BLOCK()` to enable AST emission
   - Uses `QUASI_QUOTE_BLOCK()` to emit AST nodes to the accumulator
   - Demonstrates the proper pattern for AST emission within accumulator blocks

5. **AST Generation and Manipulation**:
   - Shows construction of Try/Except AST nodes
   - Demonstrates AST parsing and verification
   - Illustrates proper AST context usage and node types

6. **AST Evaluation**:
   - Uses `_evaluate_ast_node` to evaluate AST nodes in the global context
   - Shows how to process parameter AST nodes to get actual values
   - Demonstrates integration between AST evaluation and code generation

7. **Registry Isolation**:
   - Uses `create_isolated_registry()` to create a module-level registry for test isolation
   - Implements proper registry cleanup with pytest fixtures

## Test Coverage
The test verifies that:
- The macro correctly generates try-except blocks with hygienic exception variables
- The generated code contains proper try-except structure
- Handler selection works correctly for different choices
- The original macro call is properly replaced
- Exception variable names are hygienic (using gensym pattern)
- Log messages are correctly generated based on handler choice
- Raise statements are included for "log_and_reraise" handlers
- Return statements are included for "log_and_return_none" handlers

This test demonstrates a practical application of the PPTMS for generating exception handling code with hygienic variable names and dynamic handler selection.