# Test Case Documentation: test_decorator_simple.py

## Purpose

This test file demonstrates and validates the functionality of decorator macros in the PPTMS (Python Program Transformation Macro System). It specifically tests a macro that adds logging capabilities to decorated functions, showcasing how decorators can be implemented using the macro system.

## What It Tests

1. **Decorator macro functionality**:
   - Tests the implementation of a macro that acts as a decorator
   - Validates that the macro can access and modify the decorated function
   - Ensures proper handling of decorator arguments

2. **Access to decorated function**:
   - Tests the special argument `__decorated_function__` that provides access to the decorated function
   - Validates that the decorated function's properties (like name) can be accessed
   - Ensures the original function is properly included in the generated code

3. **Code generation with logging**:
   - Tests generation of logging statements before and after the original function
   - Validates proper formatting of logging messages with function names
   - Ensures the decorator arguments are used correctly in the generated code

4. **AST manipulation**:
   - Tests the use of AST nodes to generate logging statements
   - Validates proper use of `AST_ACCUMULATOR_BLOCK` and `QUASI_QUOTE_BLOCK`
   - Ensures correct handling of function AST nodes

## Alignment with Macro System Design

This test file aligns with the PPTMS specification in several key ways:

1. **Core Components and Semantics**:
   - Uses `AST_ACCUMULATOR_BLOCK` as the accumulator/executor model component
   - Uses `QUASI_QUOTE_BLOCK` for explicit emission of AST nodes into the accumulator
   - Demonstrates the execution layer where static code in macro scope is discarded

2. **Registry System**:
   - Uses `create_isolated_registry` to create a module-level registry for test isolation
   - Implements proper registry management with `reset_registry` fixture for test isolation
   - Follows the recommended Module-Level Registry Pattern for complete test isolation

3. **AST Quoting Mechanisms**:
   - Demonstrates manual AST construction for generating logging statements
   - Shows integration with the accumulator system for code generation
   - Validates proper handling of function AST nodes through `__decorated_function__`

4. **Advanced Macro Definition**:
   - Tests pattern matching and rule-based rewriting (decorator pattern)
   - Validates handling of runtime code references in macro expansion

## Test Cases

### test_decorator_macro_with_args
- Tests the `add_logging` decorator macro with arguments
- Verifies that the macro generates logging statements before and after the original function
- Ensures the decorator arguments are properly used in logging messages
- Validates that the original function name is correctly included in logging
- Confirms that the decorator syntax is removed from the expanded code
- Checks that the original function body remains intact

## Key Features Demonstrated

1. **Decorator macro implementation**:
   ```python
   def add_logging(prefix: Placeholder[str]):
       """Macro that adds logging to a decorated function."""
       # Get the decorated function from the special argument
       decorated_func = __decorated_function__
       
       with AST_ACCUMULATOR_BLOCK() as acc:
           # Create a print statement before the function
           log_call = ast.Expr(
               value=ast.Call(
                   func=ast.Name(id='print', ctx=ast.Load()),
                   args=[ast.Constant(value=f"{prefix}: Calling function {decorated_func.name}")],
                   keywords=[]
               )
           )
           QUASI_QUOTE_BLOCK(log_call)
           
           # Add the original function
           QUASI_QUOTE_BLOCK(decorated_func)
           
           # Create a print statement after the function
           log_call2 = ast.Expr(
               value=ast.Call(
                   func=ast.Name(id='print', ctx=ast.Load()),
                   args=[ast.Constant(value=f"{prefix}: Function {decorated_func.name} completed")],
                   keywords=[]
               )
           )
           QUASI_QUOTE_BLOCK(log_call2)
   ```

2. **Special argument handling**:
   ```python
   # The __decorated_function__ special argument gives access to the original function
   decorated_func = __decorated_function__
   # Access to the decorated function's name for logging
   f"{prefix}: Calling function {decorated_func.name}"
   ```

3. **AST node generation**:
   ```python
   log_call = ast.Expr(
       value=ast.Call(
           func=ast.Name(id='print', ctx=ast.Load()),
           args=[ast.Constant(value=f"{prefix}: Calling function {decorated_func.name}")],
           keywords=[]
       )
   )
   QUASI_QUOTE_BLOCK(log_call)
   ```

4. **Decorator usage and expansion**:
   ```python
   source_code = textwrap.dedent("""
       @add_logging("DEBUG")
       def calculate(x, y):
           return x + y
   """)
   
   # After expansion:
   # print('DEBUG: Calling function calculate')
   # def calculate(x, y):
   #     return x + y
   # print('DEBUG: Function calculate completed')
   ```

This test file demonstrates how to implement decorator patterns using the PPTMS framework, showing how macros can transform decorated functions to add cross-cutting concerns like logging while maintaining the original function's behavior.