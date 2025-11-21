# Tutorial 8: Advanced Code Capture with `capture_code_block`

This tutorial explores `capture_code_block`, a decorator that allows you to capture the entire body of a function (or async function) as a list of AST nodes. This is particularly useful for defining reusable code snippets that can be injected into your generated code, maintaining their original structure and logic.

## `py_ast_templates.capture_code.capture_code_block`

The `capture_code_block` decorator transforms a function into an AST template. When the decorated function is called, it doesn't execute its Python logic; instead, it returns a list of AST nodes representing its body. This allows for the definition of complex, multi-statement code blocks that can be easily manipulated and spliced into generated code.

**Key Features:**
*   **Function Body as AST:** The entire body of the decorated function is captured as a list of AST nodes.
*   **Parameter Substitution:** Function arguments are automatically substituted into the captured AST, similar to `@ast_template`.
*   **Supports Async Functions:** Can capture the body of `async def` functions.
*   **Reusable Code Snippets:** Ideal for defining complex, multi-statement code blocks that can be reused across different macros.

**Example: `tutorial/examples/08_capture_code_block_demo.py`**

```python
import ast
import textwrap
from py_ast_templates import macro_template, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.capture_code import capture_code_block
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast

@capture_code_block
def my_captured_logic(data_source: str):
    """
    This function's body will be captured as AST nodes.
    """
    print(f"Fetching data from: {data_source}")
    raw_data = [1, 2, 3] # Simulate data fetching
    processed_data = [x * 2 for x in raw_data]
    return processed_data

@capture_code_block
async def my_async_captured_logic(url: str):
    """
    An async function whose body will be captured as AST nodes.
    """
    print(f"Making async request to: {url}")
    response = "async_response" # Simulate async operation
    return response

@macro_template
def advanced_capture_macro(source: str, api_url: str):
    """
    Macro demonstrating the use of capture_code_block.
    """
    with AST_ACCUMULATOR_BLOCK():
        # Capture the AST of my_captured_logic and splice it
        logic_nodes = my_captured_logic(data_source=source)
        QUASI_QUOTE_BLOCK(logic_nodes)

        # Capture the AST of my_async_captured_logic and splice it
        async_logic_nodes = my_async_captured_logic(url=api_url)
        QUASI_QUOTE_BLOCK(async_logic_nodes)

        # Add a call to the captured logic for demonstration
        QUASI_QUOTE_BLOCK("result_sync = my_captured_logic('database')")
        QUASI_QUOTE_BLOCK("print(f'Sync result: {result_sync}')")
        QUASI_QUOTE_BLOCK("result_async = my_async_captured_logic('api.example.com')")
        QUASI_QUOTE_BLOCK("print(f'Async result: {result_async}')")


if __name__ == "__main__":
    print("--- Expanding 'advanced_capture_macro' ---")
    
    macro_call_source = textwrap.dedent("""
    advanced_capture_macro("file.csv", "https://api.example.com/data")
    """")
    
    expander = MacroExpander(global_context=globals(), filepath="08_capture_code_block_demo.py")
    expanded_code, _ = expander.expand_macros(macro_call_source)
    
    print("\n--- Generated AST ---")
    generated_ast = ast.parse(expanded_code)
    print(ast.dump(generated_ast, indent=4))

    print("\n--- Executing Generated Code ---")
    compiled_code = compile_ast(generated_ast)
    exec_ast(compiled_code, globals(), locals())
```

**Explanation:**
*   `@capture_code_block def my_captured_logic(data_source: str):`: This function's entire body, including `print` statements, assignments, and control flow, is captured as a list of AST nodes. When `my_captured_logic("file.csv")` is called, it returns these AST nodes with `data_source` substituted.
*   `@capture_code_block async def my_async_captured_logic(url: str):`: Demonstrates that `capture_code_block` also works with `async def` functions, capturing their asynchronous logic as AST.
*   `advanced_capture_macro`: This macro uses `my_captured_logic` and `my_async_captured_logic` to generate code. The returned AST nodes are then spliced into the main accumulator using `QUASI_QUOTE_BLOCK`. The example also shows how to call the *generated* functions in the expanded code.

`capture_code_block` is a powerful tool for creating complex, multi-statement code templates that maintain the readability and structure of regular Python functions, while providing the flexibility of AST manipulation.
