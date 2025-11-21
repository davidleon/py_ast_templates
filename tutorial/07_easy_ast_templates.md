# Tutorial 7: Simplified AST Templates with `easy_ast_template`

This tutorial introduces `easy_ast_template`, a decorator that provides an even simpler way to define AST templates compared to `@ast_template`. It allows you to write Python code directly, and the decorator automatically captures its AST, making it highly intuitive for straightforward AST generation tasks.

## `py_ast_templates.easy_ast.easy_ast_template`

The `easy_ast_template` decorator captures the body of a function as an AST template. Unlike `@ast_template` which requires explicit `.apply()` or direct calls, `easy_ast_template` aims for maximum simplicity, directly returning a list of AST nodes when the decorated function is called.

**Key Features:**
*   **Maximum Simplicity:** Write regular Python code, and it becomes an AST template.
*   **Direct AST Return:** Calling the decorated function directly returns a list of AST nodes.
*   **Parameter Substitution:** Function arguments are automatically substituted into the captured AST.
*   **Ideal for Simple Blocks:** Best suited for generating small, self-contained blocks of code.

**Example: `tutorial/examples/07_easy_ast_template_demo.py`**

```python
import ast
import textwrap
from py_ast_templates import macro_template, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.easy_ast import easy_ast_template
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast

@easy_ast_template
def generate_greeting(name: str):
    """
    An easy AST template that generates a print statement.
    """
    print(f"Hello, {name}!")
    message = f"Welcome, {name}!"
    print(message)

@easy_ast_template
def generate_calculation(x: int, y: int):
    """
    An easy AST template that generates a simple calculation.
    """
    result = x * y + 5
    print(f"The result is: {result}")

@macro_template
def easy_ast_macro(user_name: str, num1: int, num2: int):
    """
    Macro demonstrating the use of easy_ast_template.
    """
    with AST_ACCUMULATOR_BLOCK():
        # Use the easy_ast_template directly
        greeting_nodes = generate_greeting(user_name)
        QUASI_QUOTE_BLOCK(greeting_nodes)

        # Use another easy_ast_template
        calculation_nodes = generate_calculation(num1, num2)
        QUASI_QUOTE_BLOCK(calculation_nodes)

if __name__ == "__main__":
    print("--- Expanding 'easy_ast_macro' ---")
    
    macro_call_source = textwrap.dedent("""
    easy_ast_macro("Alice", 10, 5)
    """")
    
    expander = MacroExpander(global_context=globals(), filepath="07_easy_ast_template_demo.py")
    expanded_code, _ = expander.expand_macros(macro_call_source)
    
    print("\n--- Generated AST ---")
    generated_ast = ast.parse(expanded_code)
    print(ast.dump(generated_ast, indent=4))

    print("\n--- Executing Generated Code ---")
    compiled_code = compile_ast(generated_ast)
    exec_ast(compiled_code, globals(), locals())
```

**Explanation:**
*   `@easy_ast_template def generate_greeting(name: str):` This function is decorated with `easy_ast_template`. When `generate_greeting("Alice")` is called within the macro expansion phase, it doesn't execute the `print` statements. Instead, it captures their AST and returns a list of AST nodes representing `print("Hello, Alice!")` and `message = "Welcome, Alice!"` followed by `print(message)`.
*   `@easy_ast_template def generate_calculation(x: int, y: int):` Similarly, this captures the AST for the calculation and print statement.
*   `easy_ast_macro`: This macro demonstrates how to use these `easy_ast_template` functions. You simply call them like regular Python functions, and they return the captured AST nodes, which are then passed to `QUASI_QUOTE_BLOCK` for inclusion in the final expanded code.

`easy_ast_template` is particularly useful when you want to quickly define and reuse small, self-contained AST patterns without the overhead of `ast_template.apply()` or the explicit AST node construction required by `structure_template`. It bridges the gap between writing Python code and generating its AST seamlessly.
