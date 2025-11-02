# Test Case Documentation: test_capture_code_independent.py

## Purpose

This test file validates the independent usage of the `CAPTURE_CODE` feature in the PPTMS (Python Program Transformation Macro System). It specifically tests scenarios where `CAPTURE_CODE` can be used without requiring an explicit accumulator, demonstrating the flexibility of the feature.

## What It Tests

1. **Independent `CAPTURE_CODE` usage**:
   - Tests `CAPTURE_CODE` with 'as' clause for independent usage
   - Validates that `CAPTURE_CODE` can be used without an explicit accumulator
   - Ensures proper capture of AST nodes in independent usage scenarios

2. **'with ... as ...' syntax with `CAPTURE_CODE`**:
   - Tests the standard 'with ... as ...' syntax for `CAPTURE_CODE`
   - Validates that the captured AST is properly assigned to the specified variable
   - Ensures correct behavior when using the context manager pattern

3. **Backward compatibility**:
   - Tests that normal usage within `AST_ACCUMULATOR_BLOCK` still works
   - Validates that existing code patterns continue to function correctly
   - Ensures no regression in the traditional usage of `CAPTURE_CODE`

## Alignment with Macro System Design

This test file aligns with the PPTMS specification in several key ways:

1. **AST Quoting: The `CAPTURE_CODE` Feature**:
   - Tests the `CAPTURE_CODE` feature as described in the specification
   - Validates that it provides a simpler alternative to manually calling `QUASI_QUOTE_BLOCK` for each statement
   - Demonstrates the flexibility of `CAPTURE_CODE` for both independent usage and traditional accumulator usage

2. **Core Components and Semantics**:
   - Tests the `@macro_template` decorator for registering functions as macros
   - Validates proper use of the accumulator/executor model where static code in macro scope is discarded
   - Ensures correct integration with `QUASI_QUOTE_BLOCK` as the explicit emission command

3. **AST Quoting Mechanisms**:
   - Demonstrates how `CAPTURE_CODE` compares to other quoting mechanisms
   - Shows the use case for bulk capture of multiple statements directly into the accumulator
   - Validates the flexibility of the feature for different usage patterns

## Test Cases

### test_capture_code_independent_usage
- Tests `CAPTURE_CODE` with 'as' clause for independent usage
- Creates a macro that uses `CAPTURE_CODE` independently without an explicit accumulator
- Validates that the macro can capture AST nodes and return them directly
- Tests the pattern where `CAPTURE_CODE` is instantiated and used in a 'with' statement

### test_capture_code_with_as_clause
- Tests `CAPTURE_CODE` using the standard 'with ... as ...' syntax
- Creates a macro that uses `CAPTURE_CODE` with the 'as' clause to capture AST nodes
- Validates that the captured AST is properly assigned to the specified variable
- Ensures correct behavior when using the context manager pattern with variable assignment

### test_capture_code_normal_usage_still_works
- Tests that normal usage within `AST_ACCUMULATOR_BLOCK` still works
- Creates a macro that uses `CAPTURE_CODE` within the traditional `AST_ACCUMULATOR_BLOCK` context
- Validates that existing code patterns continue to function correctly
- Ensures no regression in the traditional usage of `CAPTURE_CODE` with accumulators

## Key Features Demonstrated

1. **Independent usage pattern**:
   ```python
   @macro_template
   def test_macro():
       captured_ast = CAPTURE_CODE()
       with captured_ast as ast_list:
           x = 10
           y = x + 5
           print(y)
       return ast_list
   ```

2. **'with ... as ...' syntax usage**:
   ```python
   @macro_template
   def test_macro():
       with CAPTURE_CODE() as captured_ast:
           x = 10
           y = x + 5
           print(y)
       return captured_ast
   ```

3. **Traditional accumulator usage**:
   ```python
   @macro_template
   def test_macro():
       with AST_ACCUMULATOR_BLOCK() as acc:
           with CAPTURE_CODE():
               x = 10
               y = x + 5
               print(y)
       return acc
   ```

This test file demonstrates the flexibility of the `CAPTURE_CODE` feature, showing that it can be used in multiple ways while maintaining compatibility with existing code patterns and the overall PPTMS framework.