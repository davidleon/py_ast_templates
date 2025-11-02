# Test Case Documentation: test_ast_template_vision.py

## Purpose

This test file implements and validates the envisioned usage of the `@ast_template` decorator as originally conceived in the PPTMS design. It demonstrates how the decorator should work according to the vision, where developers can write code naturally and have it captured as AST nodes without execution.

## What It Tests

1. **Core `@ast_template` functionality**:
   - Capturing simple print statements as AST nodes
   - Capturing assignment statements with placeholders for dynamic values
   - Capturing complex function definitions as AST nodes

2. **Integration with `@structure_template`**:
   - Using `@ast_template` functions within `@structure_template` functions
   - Returning captured AST nodes from structure templates

3. **Vision-aligned macro implementation**:
   - The `vision_builder` macro demonstrates the intended usage pattern
   - Combines multiple structure templates to create a complete macro

4. **Handling of dynamic vs. static elements**:
   - Shows how static values can be captured with `@ast_template`
   - Demonstrates manual AST construction for dynamic variable names (acknowledging Python AST limitations)

## Alignment with Macro System Design

This test file aligns with the PPTMS specification in several key ways:

1. **Core Components and Semantics**:
   - Uses `@macro_template` to register functions as macros following the execution layer model
   - Uses `QUASI_QUOTE_BLOCK` as the explicit emission command to emit AST nodes into the accumulator
   - Demonstrates proper use of the accumulator/executor model where static code in macro scope is discarded

2. **Structure Generation with `@structure_template`**:
   - Implements `@structure_template` functions that return lists of AST nodes captured by `@ast_template`
   - Shows how structure templates can wrap ast templates to create reusable AST fragments
   - Demonstrates the Fragment Splice mechanism where lists of nodes are passed to `QUASI_QUOTE_BLOCK`

3. **AST Quoting Mechanisms**:
   - Demonstrates the envisioned usage of `@ast_template` for capturing code structures as AST data
   - Shows how `@ast_template` serves as a more intuitive way to quote code compared to manual AST construction
   - Illustrates the limitations of `@ast_template` with dynamic variable names and the need for manual AST construction in those cases

4. **Registry System**:
   - Uses `create_isolated_registry` to create a module-level registry for test isolation
   - Implements proper registry management with `reset_registry` fixture for test isolation
   - Follows the recommended Module-Level Registry Pattern for complete test isolation

## Test Cases

### test_ast_template_vision
- Tests the `vision_builder` macro which demonstrates the intended usage pattern
- Verifies that the macro correctly expands to generate:
  - Print statements captured by `@ast_template`
  - Assignment statements with calculated values
  - Function definitions captured by `@ast_template`
- Ensures the macro call is completely replaced with the expanded code
- Validates that all expected code fragments are present in the output

## Key Features Demonstrated

1. **Vision-aligned `@ast_template` usage**:
   ```python
   @ast_template
   def simple_print_template(message: str):
       print(message)  # This is captured as AST, not executed
   ```

2. **Structure template integration**:
   ```python
   @structure_template
   def simple_print_structure(message: str):
       # Direct template call as envisioned
       return simple_print_template(message)
   ```

3. **Complete macro implementation following the vision**:
   ```python
   @macro_template
   def vision_builder(name: Placeholder[str], initial_value: Placeholder[int] = 0):
       """Macro template showing exactly the envisioned usage."""
       with AST_ACCUMULATOR_BLOCK():
           # Using structure templates (internally using ast_template)
           welcome_nodes = simple_print_structure(f"Building {name} with initial value {initial_value}")
           QUASI_QUOTE_BLOCK(welcome_nodes)
   ```

This test file validates that the `@ast_template` decorator works as originally envisioned, providing a more intuitive way to capture code structures as AST nodes while acknowledging the limitations of the Python AST system for fully dynamic elements.