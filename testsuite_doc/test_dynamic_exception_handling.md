# Test Case Documentation: test_dynamic_exception_handling.py

## Purpose

This test file demonstrates and validates dynamic exception handling macros in the PPTMS (Python Program Transformation Macro System). It specifically tests a macro that can dynamically choose different exception handling strategies at compile time based on parameters, showcasing runtime decision-making capabilities within the macro system.

## What It Tests

1. **Dynamic exception handling**:
   - Tests a macro that can dynamically select different exception handling strategies
   - Validates runtime decision-making during macro expansion based on parameters
   - Ensures proper handling of different exception handler choices

2. **Compile-time parameter evaluation**:
   - Tests the use of `_evaluate_ast_node` to evaluate AST nodes during macro expansion
   - Validates that macro parameters can be processed at compile time to make decisions
   - Ensures proper integration with the macro execution environment

3. **Hygienic exception variable generation**:
   - Tests the use of `gensym` for generating hygienic exception variable names
   - Validates that exception variables are properly scoped and named
   - Ensures no naming conflicts with user code

4. **Dynamic AST construction**:
   - Tests dynamic construction of AST nodes based on runtime parameters
   - Validates conditional generation of different handler bodies
   - Ensures proper AST node creation for try/except constructs

## Alignment with Macro System Design

This test file aligns with the PPTMS specification in several key ways:

1. **Core Components and Semantics**:
   - Uses `@macro_template` to register functions as macros following the execution layer model
   - Uses `AST_ACCUMULATOR_BLOCK` as the accumulator/executor model component
   - Uses `QUASI_QUOTE_BLOCK` for explicit emission of AST nodes into the accumulator
   - Demonstrates proper use of the accumulator/executor model where static code in macro scope is discarded

2. **Hygiene Tool (`gensym`)**:
   - Tests the `gensym(prefix)` function that returns a `UniqueName` object for hygienic variable substitution
   - Validates that the `ContextSplicer` properly replaces `UniqueName` objects with unique identifier strings
   - Ensures hygienic variable naming prevents conflicts in generated code

3. **Registry System**:
   - Uses `create_isolated_registry` to create a module-level registry for test isolation
   - Implements proper registry management with `reset_registry` fixture for test isolation
   - Follows the recommended Module-Level Registry Pattern for complete test isolation

4. **AST Quoting Mechanisms**:
   - Tests manual AST construction for creating try/except blocks
   - Demonstrates the Fragment Splice mechanism where AST nodes are created and emitted into the accumulator
   - Shows integration with the accumulator system for code generation

## Test Cases

### test_simple_exception_handling_log_and_reraise
- Tests the `simple_try_catch` macro with the "log_and_reraise" handler choice
- Validates that the macro generates a try/except block with proper exception handling
- Ensures that the hygienic exception variable is correctly generated and used
- Verifies that the log message is included in the generated code
- Confirms that the `raise` statement is included for re-raising the exception
- Checks that the original code body is preserved in the generated code
- Ensures that the macro call is removed from the expanded code

### test_simple_exception_handling_log_and_return_none
- Tests the `simple_try_catch` macro with the "log_and_return_none" handler choice
- Validates that the macro generates a try/except block with proper exception handling
- Ensures that the hygienic exception variable is correctly generated and used
- Verifies that the warning message is included in the generated code
- Confirms that the `return None` statement is included for returning None
- Checks that the original code body is preserved in the generated code
- Ensures that the macro call is removed from the expanded code

## Key Features Demonstrated

1. **Dynamic exception handling macro**:
   ```python
   @macro_template
   def simple_try_catch(body_ast, handler_choice_ast):
       # 1. Generate the hygienic exception variable
       exception_var_name = gensym("e")
   
       # 2. Do all processing inside the accumulator block
       with AST_ACCUMULATOR_BLOCK():
           # Evaluate the AST nodes to get the actual values
           from py_ast_templates.quoting import _evaluate_ast_node
           handler_choice = _evaluate_ast_node(handler_choice_ast, globals())
           
           # 3. Dynamically choose the handler body (AST nodes)
           if handler_choice == "log_and_reraise":
               handler_body = [
                   ast.Expr(value=ast.Call(
                       func=ast.Name(id='print', ctx=ast.Load()),
                       args=[ast.Constant(value=f"Error: {exception_var_name.id}")],
                       keywords=[]
                   )),
                   ast.Raise(exc=None, cause=None)
               ]
           elif handler_choice == "log_and_return_none":
               handler_body = [
                   ast.Expr(value=ast.Call(
                       func=ast.Name(id='print', ctx=ast.Load()),
                       args=[ast.Constant(value=f"Warning: {exception_var_name.id}")],
                       keywords=[]
                   )),
                   ast.Return(value=ast.Constant(value=None))
               ]
           else:
               raise ValueError(f"Unknown handler choice: {handler_choice}")
   ```

2. **Runtime decision making**:
   ```python
   # Evaluate the AST nodes to get the actual values
   from py_ast_templates.quoting import _evaluate_ast_node
   handler_choice = _evaluate_ast_node(handler_choice_ast, globals())
   
   # 3. Dynamically choose the handler body (AST nodes)
   if handler_choice == "log_and_reraise":
       # Generate log and re-raise handler
   elif handler_choice == "log_and_return_none":
       # Generate log and return None handler
   ```

3. **Hygienic variable generation**:
   ```python
   # 1. Generate the hygienic exception variable
   exception_var_name = gensym("e")
   
   # Use the string ID in the except handler
   name=exception_var_name.id,
   ```

4. **AST construction for exception handling**:
   ```python
   try_except_ast = ast.Try(
       body=body_ast if isinstance(body_ast, list) else [body_ast],
       handlers=[
           ast.ExceptHandler(
               type=ast.Name(id='Exception', ctx=ast.Load()),
               name=exception_var_name.id,  # Use the string ID
               body=handler_body
           )
       ],
       orelse=[],
       finalbody=[]
   )
   ```

5. **Macro usage patterns**:
   ```python
   # Test with log_and_reraise handler
   simple_try_catch(
       print("Hello, world!"),
       "log_and_reraise"
   )
   
   # Test with log_and_return_none handler
   simple_try_catch(
       print("result = 42"),
       "log_and_return_none"
   )
   ```

This test file demonstrates how the PPTMS can implement dynamic exception handling macros that make runtime decisions during compile time based on parameters, showing the system's capability to generate different code paths based on compile-time evaluations while maintaining hygienic variable scoping.