# Tutorial 5: Bulk AST Capture with `CAPTURE_CODE`

This tutorial introduces the `CAPTURE_CODE` context manager, a convenient feature for automatically capturing multiple statements as AST nodes without the need for individual `QUASI_QUOTE_BLOCK` calls for each statement. It simplifies the process of directly injecting a block of code into the AST accumulator.

## `py_ast_templates.core.CAPTURE_CODE`

The `CAPTURE_CODE` context manager, when used within an `AST_ACCUMULATOR_BLOCK`, automatically transforms each statement inside its block into an implicit `QUASI_QUOTE_BLOCK` call. This means all code within the `CAPTURE_CODE` block is captured as AST nodes and added to the current macro accumulator.

**Key Concepts:**
*   **Simplified AST Capture**: No need to wrap every statement individually with `QUASI_QUOTE_BLOCK`.
*   **Bulk Insertion**: Captures an entire block of code as a list of AST nodes.
*   **Contextual Use**: Must be used within an `AST_ACCUMULATOR_BLOCK` to contribute to the macro's output.

**Example: `tutorial/examples/05_capture_code_demo.py`**

```python
import ast
from py_ast_templates import macro_template, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK, CAPTURE_CODE
from py_ast_templates.transformer import TemplateASTTransformer
from py_ast_templates.compiler import compile_ast, exec_ast

@macro_template
def simple_capture_macro(value: int):
    """
    Demonstrates capturing multiple statements using CAPTURE_CODE.
    """
    with AST_ACCUMULATOR_BLOCK():
        # Using CAPTURE_CODE to automatically capture multiple statements
        with CAPTURE_CODE():
            print(f"Starting calculation with value: {value}")
            result = value * 2 + 5
            if result > 10:
                print(f"Result {result} is greater than 10.")
            else:
                print(f"Result {result} is not greater than 10.")
            final_message = "Calculation complete."
            print(final_message)

        # You can still mix with explicit QUASI_QUOTE_BLOCK calls if needed
        with QUASI_QUOTE_BLOCK():
            print("This message was added with an explicit QUASI_QUOTE_BLOCK.")

if __name__ == "__main__":
    print("--- Expanding 'simple_capture_macro' with value = 3 ---")
    transformer_low = TemplateASTTransformer(template_name='simple_capture_macro', user_args={'value': 3})
    generated_ast_low = transformer_low.transform()
    print("\n--- Generated AST (value = 3) ---")
    print(ast.dump(generated_ast_low, indent=4))
    print("\n--- Executing Generated Code (value = 3) ---")
    compiled_code_low = compile_ast(generated_ast_low)
    exec_ast(compiled_code_low)

    print("\n" + "="*50 + "\n")

    print("--- Expanding 'simple_capture_macro' with value = 10 ---")
    transformer_high = TemplateASTTransformer(template_name='simple_capture_macro', user_args={'value': 10})
    generated_ast_high = transformer_high.transform()
    print("\n--- Generated AST (value = 10) ---")
    print(ast.dump(generated_ast_high, indent=4))
    print("\n--- Executing Generated Code (value = 10) ---")
    compiled_code_high = compile_ast(generated_ast_high)
    exec_ast(compiled_code_high)
```

**Explanation:**
*   `with CAPTURE_CODE():`: This block encloses several Python statements. Instead of manually writing `with QUASI_QUOTE_BLOCK():` for each `print` or assignment, `CAPTURE_CODE` handles it automatically.
*   The entire block of code inside `CAPTURE_CODE` is parsed into a list of AST nodes, and these nodes are then added to the `AST_ACCUMULATOR_BLOCK` for the `simple_capture_macro`.
*   The example also shows that you can still use `QUASI_QUOTE_BLOCK` explicitly alongside `CAPTURE_CODE` if you need finer-grained control over specific AST insertions.

`CAPTURE_CODE` is ideal for situations where you want to insert a sequence of Python statements into the generated code without the overhead of explicit AST construction or repeated `QUASI_QUOTE_BLOCK` calls, making macro definitions cleaner and more readable.
