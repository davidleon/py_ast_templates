# Test Documentation: test_simple_ast_template.py

## Overview
This test file demonstrates the basic usage of `ast_template` in the PPTMS (Python Program Transformation Macro System). It shows how to define AST templates from Python code and use them in structure templates and macros to generate code.

## Test Components

### AST Templates
- `simple_function_template`: An AST template that defines a function with parameters, local variables, conditionals, and formatted string output using the `@ast_template` decorator
- `simple_conditional_template`: An AST template that defines a conditional statement with a parameter using the `@ast_template` decorator

### Structure Templates
- `simple_function_structure`: A structure template that creates a function using the `simple_function_template` by calling its `apply()` method
- `simple_conditional_structure`: A structure template that creates a conditional using the `simple_conditional_template` with a parameter

### Macro Template
- `simple_ast_template_builder`: A macro that demonstrates basic `ast_template` usage by:
  - Using `@macro_template` decorator to register as a macro
  - Accepting a string name parameter using `Placeholder[str]`
  - Using `AST_ACCUMULATOR_BLOCK()` to enable AST emission
  - Calling structure templates to generate function and conditional code
  - Using `QUASI_QUOTE_BLOCK()` to emit the generated AST nodes

### Test Function
- `test_simple_ast_template`: Tests the macro by:
  - Creating source code that calls the macro
  - Using a MacroExpander with the module-level registry
  - Expanding the macro and verifying the generated code contains expected elements
  - Checking that the original macro call is replaced

### Registry Management
- `test_registry`: An isolated registry created using `create_isolated_registry("test_simple_ast_template")`
- `create_test_expander`: Function to create a MacroExpander with the module-level registry
- `reset_registry`: Pytest fixture to ensure registry isolation by backing up and restoring templates

## Alignment with PPTMS Specification

This test file aligns with the PPTMS specification in several key ways:

1. **AST Templates**:
   - Uses `@ast_template` decorator to define AST generation patterns from code templates
   - Demonstrates the `apply()` method for generating AST nodes from templates
   - Shows how AST templates can capture complex code structures including functions, conditionals, and formatted strings

2. **Structure Templates**:
   - Uses `@structure_template` decorator to define reusable AST generation patterns
   - Shows how structure templates can encapsulate AST template usage
   - Demonstrates parameter passing to AST templates through the `apply()` method

3. **Macro Templates**:
   - Uses `@macro_template` decorator for defining macros that emit AST nodes via the accumulator
   - Shows proper pattern for AST emission within accumulator blocks
   - Demonstrates AST manipulation for code generation

4. **Accumulator/Emitter Model**:
   - Uses `AST_ACCUMULATOR_BLOCK()` to enable AST emission
   - Uses `QUASI_QUOTE_BLOCK()` to emit AST nodes to the accumulator
   - Demonstrates the proper pattern for AST emission within accumulator blocks

5. **Registry Isolation**:
   - Uses `create_isolated_registry()` to create a module-level registry for test isolation
   - Implements proper registry cleanup with pytest fixtures

## Test Coverage
The test verifies that:
- AST templates correctly capture Python code structures as AST nodes
- Structure templates can effectively use AST templates to generate code
- Macro templates can integrate AST templates through structure templates
- The generated code contains expected function definitions, conditionals, and output statements
- The original macro call is properly replaced in the expanded code
- Registry isolation works correctly for test independence

This test demonstrates the fundamental capability of AST templates to capture complex Python code structures and use them in the macro system for code generation.