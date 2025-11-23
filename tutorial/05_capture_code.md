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
import textwrap
from py_ast_templates import macro_template, CAPTURE_CODE, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK, quasi_quote_literal # Added quasi_quote_literal
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast

@macro_template
def my_macro_with_capture_code():
    """
    Demonstrates using CAPTURE_CODE context manager.
    """
    with AST_ACCUMULATOR_BLOCK():
        # CAPTURE_CODE automatically captures the AST of the statements inside the block
        # and splices them into the accumulator.
        with CAPTURE_CODE(auto_capture=True):
            print("--- Start of captured block ---")
            value = 10
            result = value * 2 + 5
            print(f"Result is: {result}")
            
            def inner_helper(x):
                return x * x
            
            print(f"Square of 5 is: {inner_helper(5)}")
            print("--- End of captured block ---")

        # You can still use explicit QUASI_QUOTE_BLOCK if needed
        with quasi_quote_literal() as explicit_quoted_nodes: # Fixed this part
            print("This is explicitly quoted.")
        QUASI_QUOTE_BLOCK(explicit_quoted_nodes) # Fixed this part

if __name__ == "__main__":
    print("--- Expanding 'my_macro_with_capture_code' ---")
    
    macro_call_source = textwrap.dedent("""
    my_macro_with_capture_code()
    """)
    
    expander = MacroExpander(global_context=globals(), filepath="05_capture_code_demo.py")
    expanded_code, _ = expander.expand_macros(macro_call_source)
    expander.expand_and_execute(macro_call_source,direct_ast_debug=True)
    print("\n--- Generated AST ---")
    generated_ast = ast.parse(expanded_code)
    print(ast.dump(generated_ast, indent=4))

    print("\n--- Executing Generated Code ---")
    compiled_code = compile_ast(generated_ast)
    exec_ast(compiled_code, globals(), locals())
    print("Example run successfully!")
```

**Explanation:**
*   `with CAPTURE_CODE(auto_capture=True):`: This block encloses several Python statements. Instead of manually writing `with QUASI_QUOTE_BLOCK():` for each `print` or assignment, `CAPTURE_CODE` handles it automatically.
*   The entire block of code inside `CAPTURE_CODE` is parsed into a list of AST nodes, and these nodes are then added to the `AST_ACCUMULATOR_BLOCK` for the `my_macro_with_capture_code`.
*   The example also shows that you can still use `QUASI_QUOTE_BLOCK` and `quasi_quote_literal` explicitly alongside `CAPTURE_CODE` if you need finer-grained control over specific AST insertions.

`CAPTURE_CODE` is ideal for situations where you want to insert a sequence of Python statements into the generated code without the overhead of explicit AST construction or repeated `QUASI_QUOTE_BLOCK` calls, making macro definitions cleaner and more readable.