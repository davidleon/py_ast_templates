# Test Case Documentation: test_ast_template_demo.py

## Purpose

This test file demonstrates the functionality of the `@ast_template` decorator, which is a core feature of the PPTMS (Python Program Transformation Macro System). The test showcases how `@ast_template` can be used to capture code structures as AST nodes, which can then be integrated with `@structure_template` and `@macro_template` to build more complex macros.

## What It Tests

1. **`@ast_template` decorator functionality**:
   - Capturing simple print statements as AST nodes
   - Capturing fixed assignment statements as AST nodes

2. **Integration between `@ast_template`, `@structure_template`, and `@macro_template`**:
   - Using `@ast_template` within `@structure_template` to generate AST nodes
   - Using `@structure_template` within `@macro_template` to build complex macros

3. **Two distinct macro patterns**:
   - `demo_ast_template_builder`: Combines `@ast_template` with dynamic assignments
   - `demo_ast_template_fixed_builder`: Uses `@ast_template` for fixed assignments

4. **AST node emission and splicing**:
   - Using `QUASI_QUOTE_BLOCK` to emit AST nodes into the accumulator
   - Proper use of `AST_ACCUMULATOR_BLOCK` context

## Alignment with Macro System Design

This test file aligns with the PPTMS specification in several key ways:

1. **Core Components and Semantics**:
   - Uses `@macro_template` to register functions as macros
   - Uses `QUASI_QUOTE_BLOCK` as the explicit emission command to emit AST nodes into the accumulator
   - Demonstrates proper use of the accumulator/executor model where static code in macro scope is discarded

2. **Structure Generation with `@structure_template`**:
   - Implements `@structure_template` functions that return lists of AST nodes
   - Shows how `@structure_template` can wrap `@ast_template` functions to create reusable AST fragments
   - Demonstrates the Fragment Splice mechanism where lists of nodes are passed to `QUASI_QUOTE_BLOCK`

3. **Registry System**:
   - Uses `create_isolated_registry` to create a module-level registry for test isolation
   - Implements proper registry management with `reset_registry` fixture for test isolation
   - Follows the recommended Module-Level Registry Pattern for complete test isolation

4. **AST Quoting Mechanisms**:
   - Shows the use of `@ast_template` as a more intuitive way to quote code structures
   - Demonstrates integration with manual AST construction for dynamic elements

## Test Cases

### test_ast_template_demo
- Tests the `demo_ast_template_builder` macro
- Verifies that the macro correctly expands to generate print statements and assignments
- Ensures the macro call is replaced with the expanded code
- Checks that the correct values are used in the generated code

### test_ast_template_fixed_demo
- Tests the `demo_ast_template_fixed_builder` macro
- Verifies that fixed assignments captured by `@ast_template` work correctly
- Ensures the macro expansion produces the expected output

## Key Features Demonstrated

1. **`@ast_template` usage**:
   ```python
   @ast_template
   def simple_print_ast_template(message):
       print(message)
   ```

2. **Integration with `@structure_template`**:
   ```python
   @structure_template
   def simple_print_structure(message: str):
       ast_nodes = simple_print_ast_template.apply(message=message)
       return ast_nodes
   ```

3. **Macro composition**:
   ```python
   @macro_template
   def demo_ast_template_builder(name: Placeholder[str], initial_value: Placeholder[int] = 0):
       with AST_ACCUMULATOR_BLOCK():
           welcome_nodes = simple_print_structure(f"Building {name} with initial value {initial_value}")
           QUASI_QUOTE_BLOCK(welcome_nodes)
   ```

This test file effectively demonstrates how the `@ast_template` decorator simplifies AST generation by allowing developers to write code naturally and then capture it as AST nodes, which can then be composed into more complex macros using the PPTMS framework.