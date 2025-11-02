# Test Documentation: test_simple_builder_simplified.py

## Overview
This test file demonstrates a simplified implementation of class-based macros in the PPTMS (Python Program Transformation Macro System). It showcases how to use the `@macro_template_class` decorator to create class-based macros with operation queuing and AST generation capabilities.

## Test Components

### Structure Templates
- `print_operation_structure`: A structure template that generates a print statement AST node with a given message
- `assignment_operation_structure`: A structure template that generates a variable assignment AST node with a given variable name and value

### Class-based Macro
- `SimpleBuilder`: A class-based macro that demonstrates the new API by:
  - Using `@macro_template_class` decorator to register as a class macro
  - Having a constructor that accepts a name and initial value
  - Maintaining a list of operations to perform
  - Providing methods to add different types of operations (print, increment, assignment)
  - Implementing a `build()` method that generates AST nodes using structure templates

### Function-based Macro
- `build_simple_macro`: A macro that creates and uses the class-based macro by:
  - Using `@macro_template` decorator to register as a function macro
  - Accepting a name and initial value using `Placeholder` parameters
  - Using `AST_ACCUMULATOR_BLOCK()` to enable AST emission
  - Creating a `SimpleBuilder` instance and adding operations
  - Calling the builder's `build()` method to generate AST nodes
  - Using `QUASI_QUOTE_BLOCK()` to emit the generated AST nodes

### Test Function
- `test_simple_builder_macro`: Tests the simplified class-based macro by:
  - Creating source code that calls the macro with test parameters
  - Using a MacroExpander with the module-level registry
  - Expanding the macro and verifying the generated code contains expected print statements
  - Checking that the original macro call is replaced

### Registry Management
- `test_registry`: An isolated registry created using `create_isolated_registry("test_simple_builder_simplified")`
- `create_test_expander`: Function to create a MacroExpander with the module-level registry
- `reset_registry`: Pytest fixture to ensure registry isolation by backing up and restoring templates

## Alignment with PPTMS Specification

This test file aligns with the PPTMS specification in several key ways:

1. **Class-based Macros**:
   - Uses `@macro_template_class` decorator for defining class-based macros
   - Demonstrates class method local state through instance attributes
   - Shows the use of `__call__` method with return type hinting (implied through the build method)

2. **Structure Templates**:
   - Uses `@structure_template` decorator to define reusable AST generation patterns
   - Shows how structure templates can encapsulate common AST construction patterns
   - Demonstrates parameterized structure templates

3. **Operation Queuing**:
   - Shows how class-based macros can queue operations for later execution
   - Demonstrates stateful macro behavior with instance variables
   - Illustrates the builder pattern for macro construction

4. **Accumulator/Emitter Model**:
   - Uses `AST_ACCUMULATOR_BLOCK()` to enable AST emission
   - Uses `QUASI_QUOTE_BLOCK()` to emit AST nodes to the accumulator
   - Demonstrates the proper pattern for AST emission within accumulator blocks

5. **AST Generation**:
   - Shows construction of AST nodes for print statements and assignments
   - Demonstrates the use of AST.Constant, AST.Name, AST.Call, and AST.Assign nodes
   - Illustrates proper AST context usage (Load vs Store)

6. **Registry Isolation**:
   - Uses `create_isolated_registry()` to create a module-level registry for test isolation
   - Implements proper registry cleanup with pytest fixtures

## Test Coverage
The test verifies that:
- Class-based macros can be properly defined and registered
- Macros can queue operations and generate AST nodes in the correct order
- The generated code contains expected print statements with correct values
- Variable assignments are properly generated
- The original macro call is properly replaced in the expanded code
- Registry isolation works correctly for test independence

This test demonstrates a simplified but complete implementation of class-based macros with operation queuing and AST generation, showing how complex macro behavior can be built from simple components.