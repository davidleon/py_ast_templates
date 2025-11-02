# Test Documentation: test_pptms_spec_alignment.py

## Overview
This test file validates that the PPTMS (Python Program Transformation Macro System) implementation aligns with the specification. It tests critical use cases defined in the specification, including hygienic variable injection and dynamic structure generation, ensuring that the implementation meets the required functionality.

## Test Components

### Hygienic Exception Handling Test
- `test_hygienic_exception_handling`: Tests Use Case 1: Hygienic Variable Injection by:
  - Creating a `safe_execute` macro that generates a try-except block with a uniquely named exception variable
  - Using `gensym("e")` to generate a hygienic exception variable name
  - Constructing an AST.Try node with the user's code in the try block and an exception handler
  - Using `AST_ACCUMULATOR_BLOCK()` and `QUASI_QUOTE_BLOCK()` for AST emission
  - Verifying that the generated exception variable name follows the `__e_` pattern

### Dynamic Structure Generation Test
- `test_dynamic_structure_generation`: Tests Use Case 2: Dynamic Structure Generation by:
  - Creating a `conditional_block` macro that chooses between two code blocks based on a condition
  - Using conditional logic within the macro to determine which AST to generate
  - Emitting different print statements based on the boolean condition
  - Verifying that the correct code block is generated for each condition

### Registry Management
- `test_registry`: An isolated registry created using `create_isolated_registry("test_pptms_spec_alignment")`
- `create_test_expander`: Function to create a MacroExpander with the module-level registry
- `reset_registry`: Pytest fixture to ensure registry isolation by backing up and restoring templates

## Alignment with PPTMS Specification

This test file directly validates key aspects of the PPTMS specification:

1. **Hygiene Implementation**:
   - Uses `gensym("e")` to generate hygienic variable names as specified
   - Ensures unique exception variable names to prevent variable capture issues
   - Demonstrates proper hygiene in exception handling contexts

2. **Macro Templates**:
   - Uses `@macro_template` decorator for defining macros that emit AST nodes via the accumulator
   - Shows proper pattern for AST emission within accumulator blocks
   - Demonstrates AST manipulation for code generation

3. **Accumulator/Emitter Model**:
   - Uses `AST_ACCUMULATOR_BLOCK()` to enable AST emission
   - Uses `QUASI_QUOTE_BLOCK()` to emit AST nodes to the accumulator
   - Demonstrates the proper pattern for AST emission within accumulator blocks

4. **Dynamic Code Generation**:
   - Shows conditional code generation based on macro parameters
   - Demonstrates runtime decision making in macro expansion
   - Validates that macros can generate different structures based on input

5. **AST Generation and Manipulation**:
   - Shows construction of Try/Except AST nodes
   - Demonstrates AST parsing and verification
   - Illustrates proper AST context usage and node types

6. **Registry Isolation**:
   - Uses `create_isolated_registry()` to create a module-level registry for test isolation
   - Implements proper registry cleanup with pytest fixtures

## Test Coverage
The test suite provides comprehensive coverage of:

1. **Hygienic Variable Injection**:
   - Proper generation of unique exception variable names using gensym
   - Verification that generated names follow the expected pattern
   - Confirmation that try-except blocks are correctly constructed

2. **Dynamic Structure Generation**:
   - Correct code generation based on boolean conditions
   - Verification that different code paths produce different outputs
   - Testing of conditional logic within macro expansions

3. **AST Validation**:
   - Parsing of expanded code to verify valid AST structure
   - Walking through AST nodes to verify expected constructs
   - Validation of specific AST node types and values

4. **Specification Compliance**:
   - Direct validation of use cases defined in the PPTMS specification
   - Verification that implementation matches specification requirements
   - Testing of core functionality as defined in the specification

This test ensures that the PPTMS implementation properly aligns with the specification for critical use cases, particularly focusing on hygiene and dynamic structure generation capabilities.