# Test Documentation: test_macro_class_new_style.py

## Overview
This test file demonstrates the new style implementation of class-based macros in the PPTMS (Python Program Transformation Macro System). It showcases how to use the `@macro_template_class` decorator to create class-based macros with instance state.

## Test Components

### Structure Templates
- `print_statement_structure`: A structure template that generates a print statement AST node with a given message.
- `assignment_statement_structure`: A structure template that generates a variable assignment AST node with a given variable name and value.

### Class-based Macro
- `MyClassMacro`: A class-based macro that demonstrates the new style:
  - Uses `@macro_template_class` decorator to register the class as a macro
  - Has a constructor that accepts parameters (`name` and `value`) which become instance attributes
  - Implements `__call__` method that returns `None` and uses the accumulator system
  - Uses `AST_ACCUMULATOR_BLOCK()` to emit generated AST nodes
  - Calls structure templates to generate print and assignment statements
  - Emits the generated nodes using `QUASI_QUOTE_BLOCK()`

### Test Function
- `test_class_macro_expansion_new_style`: Tests the class-based macro by:
  - Creating source code that calls the macro
  - Using the MacroExpander to expand the macro
  - Verifying that the generated code contains the expected print statement and assignment
  - Ensuring the original macro call is replaced

## Alignment with PPTMS Specification

This test file aligns with the PPTMS specification in several key ways:

1. **Class-based Macros**:
   - Uses `@macro_template_class` decorator for defining class-based macros
   - Demonstrates class method local state through instance attributes
   - Shows the use of `__call__` method with return type hinting

2. **Structure Templates**:
   - Uses `@structure_template` decorator to define reusable AST generation patterns
   - Shows how structure templates can encapsulate common AST construction patterns

3. **Accumulator/Emitter Model**:
   - Uses `AST_ACCUMULATOR_BLOCK()` to enable AST emission
   - Uses `QUASI_QUOTE_BLOCK()` to emit AST nodes to the accumulator
   - Demonstrates the proper pattern for AST emission within accumulator blocks

4. **AST Generation**:
   - Shows construction of AST nodes for print statements and assignments
   - Demonstrates the use of AST.Constant, AST.Name, AST.Call, and AST.Assign nodes
   - Illustrates proper AST context usage (Load vs Store)

## Test Coverage
The test verifies that:
- The class-based macro correctly expands with the provided parameters
- The generated code contains the expected print statement with the correct message
- The generated code contains the expected variable assignment with the correct value
- The original macro call is properly replaced in the expanded code

This test demonstrates the proper usage of class-based macros in the PPTMS, which allow for stateful macro behavior with instance variables.