# Test Case Documentation: test_exception_interpreter.py

## Purpose

This test file validates the exception interpretation and source mapping functionality in the PPTMS (Python Program Transformation Macro System). It specifically tests how the system handles exceptions that occur in generated code and maps them back to their original source locations in the macro templates, providing enhanced debugging capabilities.

## What It Tests

1. **Exception interpretation in generated code**:
   - Tests the ability to catch and interpret exceptions that occur in macro-generated code
   - Validates that exceptions are properly propagated from subprocess execution
   - Ensures that the exception interpreter can handle ZeroDivisionError in generated code

2. **Source mapping for macro-generated code**:
   - Tests the mapping of exceptions from generated code back to original macro source locations
   - Validates that traceback information correctly references the original macro call site
   - Ensures proper line number mapping between generated code and source templates

3. **Subprocess execution with exception handling**:
   - Tests execution of macro-generated code in a subprocess environment
   - Validates proper installation and uninstallation of exception hooks
   - Ensures that exception hooks correctly modify traceback information

4. **Integration with class-based macros**:
   - Tests the integration of `@macro_template_class` with exception handling
   - Validates that class-based macros can generate code that properly triggers exceptions
   - Ensures proper use of `@structure_template` within class-based macros

## Alignment with Macro System Design

This test file aligns with the PPTMS specification in several key ways:

1. **Advanced Debugging and Source Mapping**:
   - Tests the source map precision feature that maps generated code line numbers to template source line numbers
   - Validates the debugging tools that provide template-to-source line mapping for better user experience
   - Ensures proper error reporting with source line mapping as mentioned in the specification

2. **Class-Method Local State (`@macro_template_class`)**:
   - Tests the `@macro_template_class` decorator for managing state during AST fragment generation
   - Validates proper encapsulation of state within a single AST fragment generation
   - Ensures non-hygienic state management through `self.property`

3. **Structural Generation (`@structure_template`)**:
   - Tests the `@structure_template` innovation for defining functions that return AST nodes
   - Validates proper wrapping of functions that capture internal AST emissions into a local accumulator
   - Ensures the Fragment Splice mechanism where lists of nodes are returned by function calls

4. **Correctness Layer**:
   - Tests the `install_exception_hook` and `uninstall_exception_hook` functions for error handling
   - Validates proper integration with the compilation and execution components
   - Ensures that debugging information is correctly propagated through the macro expansion pipeline

## Test Cases

### test_exception_interpretation_subprocess
- Tests exception interpretation when executing macro-generated code in a subprocess
- Validates that a ZeroDivisionError in generated code is properly caught and interpreted
- Ensures that the exception hook correctly maps the error back to the original macro source
- Verifies that the traceback information includes the correct file name and line number
- Confirms that the specific operation that caused the error (1 / 0) is shown in the output
- Tests the complete pipeline from macro expansion to code execution with exception handling

## Key Features Demonstrated

1. **Class-based macro with error generation**:
   ```python
   @macro_template_class
   class ErrorMacro:
       def __init__(self, value: int):
           self.value = value
   
       def __call__(self) -> None:
           with AST_ACCUMULATOR_BLOCK():
               # Call the structure template to get the AST nodes
               nodes = _error_ast_structure()
               # Emit the nodes into the accumulator
               QUASI_QUOTE_BLOCK(nodes)
   ```

2. **Structure template for error AST**:
   ```python
   @structure_template
   def _error_ast_structure():
       # The content here is what would be emitted
       QUASI_QUOTE_BLOCK([
           ast.Pass(), # Added to prevent the code from being treated as a docstring
           ast.Expr(value=ast.BinOp(
               left=ast.Constant(value=1),
               op=ast.Div(),
               right=ast.Constant(value=0) # This will cause a ZeroDivisionError
           ))
       ])
   ```

3. **Exception hook installation and usage**:
   ```python
   # Install the exception hook before executing generated code
   install_exception_hook(source_map_data, expanded_code)
   
   # Execute the generated code
   compiled_ast = ast.parse(expanded_code, filename="<macro_generated_code>")
   compiled_code_obj = compile_ast(compiled_ast, filename="<macro_generated_code>")
   exec_ast(compiled_code_obj, {}, {})
   
   # Uninstall the exception hook after execution
   uninstall_exception_hook()
   ```

4. **Subprocess execution for isolated testing**:
   ```python
   # Create a temporary script to run in a subprocess
   temp_script_path = tmp_path / "temp_script.py"
   
   # Execute in subprocess to isolate exception handling
   result = subprocess.run(
       [sys.executable, str(temp_script_path)],
       capture_output=True,
       text=True,
       check=False,
       env=env
   )
   ```

5. **Source mapping validation**:
   ```python
   # Assertions to validate proper source mapping
   assert "ZeroDivisionError: division by zero" in output
   assert "File \"test_source.py\", line 5, in <macro_call> (expanded from macro 'ErrorMacro')" in output
   assert "1 / 0" in output
   ```

This test file demonstrates how the PPTMS provides enhanced debugging capabilities by mapping exceptions that occur in generated code back to their original source locations in macro templates, making it easier for developers to debug macro-generated code.