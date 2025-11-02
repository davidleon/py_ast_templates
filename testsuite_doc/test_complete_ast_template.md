# Test Case Documentation: test_complete_ast_template.py

## Purpose

This test file demonstrates and validates the complete elimination of manual AST construction in the PPTMS (Python Program Transformation Macro System). It showcases how `@ast_template` and `@structure_template` can be used together with gensym variables to create complex macros without requiring manual AST node construction.

## What It Tests

1. **Complete elimination of manual AST construction**:
   - Tests the use of `@ast_template` to capture code structures as AST nodes
   - Validates integration of `@ast_template` with `@structure_template`
   - Demonstrates how complex macros can be built without manual AST construction

2. **Gensym integration with AST templates**:
   - Tests proper usage of gensym variables for hygienic substitution
   - Validates that gensym variables are correctly substituted in the final output
   - Ensures hygienic variable naming prevents naming conflicts

3. **Complex macro composition**:
   - Tests the composition of multiple templates to create a complete macro
   - Validates integration of print statements, assignments, conditionals, and function definitions
   - Demonstrates the use of `QUASI_QUOTE_BLOCK` with template outputs

4. **Template hierarchy and reusability**:
   - Tests the layered approach of `@ast_template` -> `@structure_template` -> `@macro_template`
   - Validates that templates can be reused across different contexts
   - Ensures proper separation of concerns in template design

## Alignment with Macro System Design

This test file aligns with the PPTMS specification in several key ways:

1. **Core Components and Semantics**:
   - Uses `@macro_template` to register functions as macros following the execution layer model
   - Uses `QUASI_QUOTE_BLOCK` as the explicit emission command to emit AST nodes into the accumulator
   - Demonstrates proper use of the accumulator/executor model where static code in macro scope is discarded

2. **Hygiene Tool (`gensym`)**:
   - Tests the `gensym(prefix)` function that returns a `UniqueName` object for hygienic variable substitution
   - Validates that the `ContextSplicer` properly replaces `UniqueName` objects with unique identifier strings
   - Ensures hygienic variable naming prevents conflicts in generated code

3. **Structural Generation (`@structure_template`)**:
   - Implements `@structure_template` functions that return lists of AST nodes captured by `@ast_template`
   - Shows how structure templates can wrap ast templates to create reusable AST fragments
   - Demonstrates the Fragment Splice mechanism where lists of nodes are passed to `QUASI_QUOTE_BLOCK`

4. **Registry System**:
   - Uses `create_isolated_registry` to create a module-level registry for test isolation
   - Implements proper registry management with `reset_registry` fixture for test isolation
   - Follows the recommended Module-Level Registry Pattern for complete test isolation

## Test Cases

### test_complete_ast_template
- Tests the `complete_builder` macro that demonstrates complete elimination of manual AST construction
- Validates that gensym variables are properly substituted with unique identifiers
- Ensures that all expected code constructs are present in the expanded output:
  - Print statements captured by templates
  - Variable assignments with gensym variables
  - Conditional logic with gensym variables
  - Function definitions captured by templates
- Verifies that the macro call is completely replaced with the expanded code
- Confirms that gensym patterns match the expected format

## Key Features Demonstrated

1. **Complete AST template usage**:
   ```python
   @ast_template
   def print_template(message):
       print(message)
   
   @ast_template
   def assignment_template(var_name, value):
       var_name = value
   ```

2. **Structure template integration with gensym**:
   ```python
   @structure_template
   def print_structure(message):
       """Structure template for print statements."""
       return print_template(message)
   
   @structure_template
   def assignment_structure(var_name, value):
       """Structure template for assignments using gensym."""
       return assignment_template(var_name, value)
   ```

3. **Macro template with complete template composition**:
   ```python
   @macro_template
   def complete_builder(name: Placeholder[str], threshold: Placeholder[int] = 5):
       with AST_ACCUMULATOR_BLOCK():
           # Create gensym variables for hygiene
           temp_var = gensym("temp")
           result_var = gensym("result")
           
           # Use templates with gensym variables
           print_nodes = print_structure(f"Building {name} with threshold {threshold}")
           QUASI_QUOTE_BLOCK(print_nodes)
   ```

4. **Gensym pattern validation**:
   ```python
   # Check that gensym variables were properly substituted
   temp_pattern = r"__temp_[a-f0-9]{8}__"
   result_pattern = r"__result_[a-f0-9]{8}__"
   ```

This test file demonstrates the power of the PPTMS template system, showing how complex macros can be built entirely from templates without requiring manual AST construction, while maintaining hygienic variable naming through gensym integration.