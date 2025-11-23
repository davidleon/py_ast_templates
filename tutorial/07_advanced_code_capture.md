# Tutorial 7: Advanced Code Capture with `capture_code_block`

This tutorial explores `capture_code_block`, a decorator that allows you to capture the entire body of a function (or async function) as a list of AST nodes. This is particularly useful for defining reusable code snippets that can be injected into your generated code, maintaining their original structure and logic.

## `py_ast_templates.capture_code.capture_code_block`

The `capture_code_block` decorator transforms a function into an AST template. When the decorated function is called, it doesn't execute its Python logic; instead, it returns a list of AST nodes representing its body. This allows for the definition of complex, multi-statement code blocks that can be easily manipulated and spliced into generated code.

**Key Features:**
*   **Function Body as AST:** The entire body of the decorated function is captured as a list of AST nodes.
*   **Parameter Substitution:** Function arguments are automatically substituted into the captured AST, similar to `@ast_template`.
*   **Supports Async Functions:** Can capture the body of `async def` functions.
*   **Reusable Code Snippets:** Ideal for defining complex, multi-statement code blocks that can be reused across different macros.

**Example: `tutorial/examples/07_capture_code_block_demo.py`**

```python
import ast
import textwrap
from py_ast_templates import macro_template, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.capture_code import capture_code_block
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast

# Define the functions whose bodies will be captured
# These functions are NOT decorated with @capture_code_block here
# Instead, we will use capture_code_block on their source later.

def _my_logic_body(data_source: str):
    print(f"Fetching data from: {data_source}")
    raw_data = [1, 2, 3] # Simulate data fetching
    processed_data = [x * 2 for x in raw_data]
    return processed_data

async def _my_async_logic_body(url: str):
    print(f"Making async request to: {url}")
    response = "async_response" # Simulate async operation
    return response

@macro_template
def advanced_capture_macro(source: str, api_url: str):
    """
    Macro demonstrating the use of capture_code_block.
    """
    with AST_ACCUMULATOR_BLOCK():
        # Use capture_code_block to get the AST body of _my_logic_body
        captured_logic_body = capture_code_block(_my_logic_body)
        
        # Manually construct the function definition for my_captured_logic
        my_captured_logic_func_def = ast.FunctionDef(
            name='my_captured_logic',
            args=ast.arguments(
                posonlyargs=[],
                args=[ast.arg(arg='data_source', annotation=ast.Name(id='str', ctx=ast.Load()))],
                vararg=None,
                kwonlyargs=[],
                kw_defaults=[],
                kwarg=None,
                defaults=[]
            ),
            body=captured_logic_body, # Use the captured body
            decorator_list=[],
            returns=None
        )
        QUASI_QUOTE_BLOCK(my_captured_logic_func_def)

        # Use capture_code_block to get the AST body of _my_async_logic_body
        captured_async_logic_body = capture_code_block(_my_async_logic_body)

        # Manually construct the function definition for my_async_captured_logic
        my_async_captured_logic_func_def = ast.AsyncFunctionDef( # Use AsyncFunctionDef
            name='my_async_captured_logic',
            args=ast.arguments(
                posonlyargs=[],
                args=[ast.arg(arg='url', annotation=ast.Name(id='str', ctx=ast.Load()))],
                vararg=None,
                kwonlyargs=[],
                kw_defaults=[],
                kwarg=None,
                defaults=[]
            ),
            body=captured_async_logic_body, # Use the captured body
            decorator_list=[],
            returns=None
        )
        QUASI_QUOTE_BLOCK(my_async_captured_logic_func_def)

        # Now, call the generated functions for demonstration
        QUASI_QUOTE_BLOCK(f"result_sync = my_captured_logic('{source}')")
        QUASI_QUOTE_BLOCK("print(f'Sync result: {result_sync}')")
        QUASI_QUOTE_BLOCK(f"result_async = my_async_captured_logic('{api_url}')")
        QUASI_QUOTE_BLOCK("print(f'Async result: {result_async}')")


if __name__ == "__main__":
    print("--- Expanding 'advanced_capture_macro' ---")
    
    macro_call_source = textwrap.dedent("""
    advanced_capture_macro("file.csv", "https://api.example.com/data")
    """ )
    
    expander = MacroExpander(global_context=globals(), filepath="07_capture_code_block_demo.py")
    expanded_code, _ = expander.expand_macros(macro_call_source)
    
    print("\n--- Generated AST ---")
    generated_ast = ast.parse(expanded_code)
    print(ast.dump(generated_ast, indent=4))

    print("\n--- Executing Generated Code ---")
    compiled_code = compile_ast(generated_ast)
    exec_ast(compiled_code, globals(), locals())
    print("Example run successfully!")
```

**Explanation:**
*   `capture_code_block(function)`: This function takes an undecorated function and returns its body as a list of AST nodes.
*   `captured_logic_body = capture_code_block(_my_logic_body)`: Captures the AST of `_my_logic_body` function body.
*   `ast.FunctionDef(...)` and `ast.AsyncFunctionDef(...)`: Manually construct AST function definitions with the captured body.
*   `QUASI_QUOTE_BLOCK(my_captured_logic_func_def)`: Splice the constructed function definition into the macro's output.

`capture_code_block` is a powerful tool for creating complex, multi-statement code templates that maintain the readability and structure of regular Python functions, while providing the flexibility of AST manipulation.