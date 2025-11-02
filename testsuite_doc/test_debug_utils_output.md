# Test Case Documentation: test_debug_utils_output.py

## Purpose

This test file validates the error hinting and source mapping functionality in the PPTMS (Python Program Transformation Macro System). It specifically tests the `print_template_error_hint` function from the debug utilities module, which provides enhanced error reporting by mapping generated code errors back to their original template source locations.

## What It Tests

1. **Error hinting functionality**:
   - Tests the `print_template_error_hint` function's ability to provide meaningful error messages
   - Validates mapping of generated code errors back to template source locations
   - Ensures proper highlighting of error lines in template source code

2. **Source mapping accuracy**:
   - Tests accurate mapping between generated code line numbers and template line numbers
   - Validates handling of different error locations (first line, last line, middle lines)
   - Ensures proper mapping for complex template structures

3. **Various error scenarios**:
   - Tests direct error snippets in generated code
   - Validates error handling for external function calls
   - Tests error reporting for first and last line errors
   - Ensures proper handling of nested templates and complex structures

4. **Corner cases and complex templates**:
   - Tests error reporting for nested function structures
   - Validates handling of multiline decorator templates
   - Tests complex nested function templates with decorators
   - Ensures proper error reporting for templates with inline comments
   - Validates templates with multiple potential error points
   - Tests templates with complex decorator structures

## Alignment with Macro System Design

This test file aligns with the PPTMS specification in several key ways:

1. **Advanced Debugging and Source Mapping**:
   - Tests the source map precision feature that maps generated code line numbers to template source line numbers
   - Validates the debugging tools that provide template-to-source line mapping for better user experience
   - Ensures proper error hinting when generated code throws an error

2. **Correctness Layer**:
   - Tests the `SourceMap` and `SourceMapEntry` components that track template-to-generated line mappings
   - Validates proper error reporting mechanisms that are essential for a production-ready system
   - Ensures that debugging information is correctly propagated through the macro expansion pipeline

3. **Core Components and Semantics**:
   - Tests integration with `@macro_template` and `@structure_template` decorators
   - Validates proper use of `gensym` for hygienic variable generation
   - Ensures correct handling of `AST_ACCUMULATOR_BLOCK` and `QUASI_QUOTE_BLOCK`

4. **Registry System**:
   - Uses `create_isolated_registry` for test isolation
   - Implements proper registry management with test fixtures
   - Follows the recommended Module-Level Registry Pattern

## Test Cases

### test_direct_error_snippet
- Tests error hinting for direct errors in generated code
- Validates mapping of generated code line 2 to the correct template error line
- Ensures proper error type and message reporting
- Verifies that error lines are properly highlighted in the output snippet

### test_called_func_error_snippet
- Tests error hinting for errors originating in external functions called by generated code
- Validates handling of external function errors with appropriate fallback messages
- Ensures proper error type and message reporting for external function calls

### test_first_line_error_snippet
- Tests error hinting for errors occurring on the first line of generated code
- Validates mapping to the correct template error line
- Ensures proper context lines are shown in the error snippet (previous and next lines)

### test_last_line_error_snippet
- Tests error hinting for errors occurring on the last line of generated code
- Validates handling of edge cases where source map entries may not exist
- Ensures appropriate error messages for unmapped error locations

### test_nested_template_error_snippet
- Tests error hinting for nested function structures
- Validates error reporting for complex template hierarchies
- Ensures proper handling of nested function calls and error propagation

### test_multiline_decorator_template_error_snippet
- Tests error hinting for templates with multiline decorators
- Validates mapping of generated code line 6 to the correct template error line
- Ensures proper error reporting for decorated functions

### test_complex_nested_template_error_snippet
- Tests error hinting for complex nested function templates with decorators
- Validates mapping of generated code line 8 to the correct template error line
- Ensures proper error reporting for multi-level nested functions

### test_inline_comment_complex_template_error_snippet
- Tests error hinting for templates with complex inline operations
- Validates mapping of generated code line 5 to the correct template error line
- Ensures proper error reporting for complex arithmetic expressions

### test_template_with_multiple_errors_snippet
- Tests error hinting for templates with multiple potential error points
- Validates mapping of generated code line 5 to the correct template error line
- Ensures proper error reporting for conditional error scenarios

### test_template_with_complex_decorator_error_snippet
- Tests error hinting for templates with complex decorator structures
- Validates mapping of generated code line 7 to the correct template error line
- Ensures proper error reporting for complex decorator configurations

### test_standard_template_without_quasi_quote_literal
- Tests error hinting for standard templates without `quasi_quote_literal`
- Validates mapping of generated code errors to template source locations
- Ensures proper error reporting for basic template structures

## Key Features Demonstrated

1. **Error hinting with source mapping**:
   ```python
   # Execute the generated function and catch the exception
   excinfo = None
   try:
       generated_func()
   except ZeroDivisionError as e:
       excinfo = pytest.ExceptionInfo.from_exc_info(sys.exc_info())
   
   # Use the debug utility to print error hints
   minimal_transformer = MinimalTransformerForDebug(source_map_data, template_func, template_name)
   print_template_error_hint(excinfo.value, minimal_transformer, os.path.abspath(__file__))
   ```

2. **Complex template structures**:
   ```python
   @structure_template
   def _complex_nested_function_structure(outer: UniqueName):
       # Creates nested functions with decorators and complex error scenarios
       inner_helper_ast = ast.FunctionDef(
           name='inner_helper',
           body=[
               ast.FunctionDef(
                   name='_inner',
                   body=[
                       ast.If(
                           test=ast.Compare(...),
                           body=[
                               ast.Return(
                                   value=ast.BinOp(
                                       left=ast.Constant(value=1),
                                       op=ast.Div(),  # Error location
                                       right=ast.Constant(value=0)
                                   )
                               )
                           ],
                           orelse=[...]
                       )
                   ],
                   decorator_list=[]
               ),
               ast.Return(...)
           ],
           decorator_list=[ast.Name(id='nested_decorator', ctx=ast.Load())],
           returns=None
       )
       QUASI_QUOTE_BLOCK([inner_helper_ast, generated_function_ast])
   ```

3. **Source mapping validation**:
   ```python
   match = re.search(r"The error in generated code line (\d+) corresponds to template '.*' line (\d+).", output)
   output_generated_line = int(match.group(1))
   output_template_line = int(match.group(2))
   
   assert output_generated_line == 8  # Expected generated line
   assert output_template_line == template_error_line  # Expected template line
   ```

4. **Error context display**:
   ```python
   # Check that the error line is properly highlighted in the snippet
   highlight_pattern = rf">\s+{template_error_line}\s+{re.escape(actual_code)}"
   assert re.search(highlight_pattern, output)
   
   # Check context lines
   assert f"  {template_error_line - 1:4d} {line.strip()}" in output
   assert f"  {template_error_line + 1:4d} {line.strip()}" in output
   ```

This test file ensures that the debugging and error reporting functionality of the PPTMS works correctly, providing developers with meaningful error messages that map generated code errors back to their original template source locations, which is essential for a good user experience as mentioned in the PPTMS specification.