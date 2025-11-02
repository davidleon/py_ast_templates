# Test Documentation: test_minimal_ast_manipulation_new_style.py

## Overview
This test file demonstrates the new style implementation of macros in the PPTMS with a focus on minimal AST manipulation. It showcases how to use `@ast_template` and `@structure_template` decorators to reduce manual AST construction while maintaining the power of the macro system.

## Test Components

### AST Templates
- `simple_print_structure_ast`: An AST template that defines a simple print statement pattern using the `@ast_template` decorator.
- `simple_assignment`: An AST template that defines a simple assignment pattern using the `@ast_template` decorator.

### Structure Templates
- `simple_print_structure`: A structure template that generates a simple print statement by:
  - Using the `simple_print_structure_ast` AST template with the `apply()` method
  - Returning the generated AST nodes
- `simple_assignment_structure`: A structure template that generates a simple assignment by:
  - Using manual AST construction with minimal complexity
  - Creating an `ast.Assign` node with a target and constant value
  - Returning the assignment AST node

### Macro Template
- `simple_builder`: A macro that demonstrates minimal AST manipulation by:
  - Using `@macro_template` decorator to register the function as a macro
  - Accepting a name and initial value as parameters
  - Using `AST_ACCUMULATOR_BLOCK()` to enable AST emission
  - Calling structure templates to generate print statements and assignments
  - Using `QUASI_QUOTE_BLOCK()` to emit the generated AST nodes

### Test Function
- `test_minimal_ast_manipulation_new_style`: Tests the macro by:
  - Creating source code that calls the macro with test parameters
  - Using the MacroExpander to expand the macro
  - Verifying that the generated code contains the expected print statements and assignment
  - Ensuring the original macro call is replaced

## Alignment with PPTMS Specification

This test file aligns with the PPTMS specification in several key ways:

1. **AST Templates**:
   - Uses `@ast_template` decorator to define AST generation patterns from code templates
   - Demonstrates the `apply()` method for generating AST nodes from templates
   - Shows how AST templates can reduce manual AST construction

2. **Structure Templates**:
   - Uses `@structure_template` decorator to define reusable AST generation patterns
   - Shows how structure templates can encapsulate both AST template usage and manual construction
   - Demonstrates the return pattern for AST nodes from structure templates

3. **Macro Templates**:
   - Uses `@macro_template` decorator to define macros that emit AST nodes via the accumulator
   - Demonstrates the use of `AST_ACCUMULATOR_BLOCK()` and `QUASI_QUOTE_BLOCK()` for AST emission
   - Shows proper pattern for calling structure templates from macro functions

4. **Accumulator/Emitter Model**:
   - Uses `AST_ACCUMULATOR_BLOCK()` to enable AST emission
   - Uses `QUASI_QUOTE_BLOCK()` to emit AST nodes to the accumulator
   - Demonstrates the proper pattern for AST emission within accumulator blocks

5. **Minimal AST Manipulation**:
   - Shows how to reduce manual AST construction through AST templates
   - Demonstrates when manual construction is still necessary
   - Illustrates the balance between template-based and manual AST generation

6. **Registry Isolation**:
   - Uses `create_isolated_registry()` to create a module-level registry for test isolation
   - Implements proper registry cleanup with pytest fixtures

## Test Coverage
The test verifies that:
- The macro correctly expands with the provided parameters
- The generated code contains the expected print statements with the correct messages
- The generated code contains the expected variable assignment with the correct value
- The original macro call is properly replaced in the expanded code
- Both AST template-based and manual AST construction approaches work correctly

This test demonstrates how the PPTMS enables minimal AST manipulation through the combination of AST templates and structure templates, reducing the complexity of manual AST construction while maintaining the flexibility to use it when needed.