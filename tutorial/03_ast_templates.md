# Tutorial 3: Defining Reusable AST Patterns with `@ast_template`

This tutorial explores the `@ast_template` decorator, a powerful feature that allows you to define reusable AST patterns using natural Python syntax. This significantly simplifies AST construction by letting you write regular Python code instead of manually building AST nodes.

## `py_ast_templates.core.ast_template`

The `@ast_template` decorator captures a function's body as an AST template. This template can then be "instantiated" or "applied" with specific values for its parameters, generating the corresponding AST nodes.

**Key Features:**
*   **Natural Syntax**: Define AST patterns using regular Python functions, making them easy to read and write.
*   **Direct Call & Explicit Apply**: Templates can be called directly like functions (`template(args)`) or by using the explicit `apply()` method (`template.apply(args)`). Both achieve parameter substitution.
*   **Parameter Substitution**: Arguments passed to the template (either directly or via `apply()`) are used to substitute placeholder values within the captured AST.
*   **Gensym Support**: Works seamlessly with `gensym` symbols for hygienic variable generation, preventing name collisions.
*   **Reusability**: Define a template once and apply it multiple times with different parameters.
*   **Integration**: Designed to work seamlessly with `@structure_template` and `@macro_template`.

**Example: `tutorial/examples/03_print_template.py`**

```python
from py_ast_templates import ast_template, structure_template, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK, macro_template, gensym
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast
import ast
import textwrap

# 1. Define a simple AST template
@ast_template
def print_message_template(message):
    """
    An AST template that generates a print statement.
    """
    print(message)

# Template for hygienic variable usage
@ast_template
def process_data_template(data_var, msg_value):
    data_var = msg_value.upper()
    print(f"Processed data: {data_var}")

# 2. Use the AST template within a structure template
@structure_template
def print_structure(msg: str, prefix: str = "Info"):
    """
    A structure template that uses print_message_template.
    Demonstrates both direct call and explicit apply.
    """
    # Direct call syntax - more elegant and intuitive
    nodes_1 = print_message_template(f"{prefix}: {msg}")
    
    # Explicit apply method - also works
    nodes_2 = print_message_template.apply(message=f"DEBUG: {msg}")
    
    # QUASI_QUOTE_BLOCK can accept a list of nodes
    QUASI_QUOTE_BLOCK([nodes_1, nodes_2])

    # Example with gensym for hygienic assignment
    temp_var = gensym("data")
    
    # Use ast_template to safely substitute the hygienic variable
    nodes_3 = process_data_template.apply(data_var=temp_var, msg_value=msg)
    
    QUASI_QUOTE_BLOCK(nodes_3)

@macro_template
def generate_print_macro(input_message: str):
    """
    A macro that uses print_structure to generate print statements.
    """
    with AST_ACCUMULATOR_BLOCK():
        # Call the structure template to get the generated AST nodes
        print_nodes = print_structure(input_message, prefix="LOG")
        # Splice the nodes into the main macro output
        QUASI_QUOTE_BLOCK(print_nodes)

if __name__ == "__main__":
    print("--- Expanding 'generate_print_macro' ---")
    
    macro_call_source = textwrap.dedent("""
    generate_print_macro('hello from ast_template')
    """)
    
    expander = MacroExpander(global_context=globals(), filepath="03_print_template.py")
    expanded_code, _ = expander.expand_macros(macro_call_source)
    
    print("\n--- Generated AST ---")
    generated_ast = ast.parse(expanded_code)
    print(ast.dump(generated_ast, indent=4))

    print("\n--- Executing Generated Code ---")
    compiled_code = compile_ast(generated_ast)
    exec_ast(compiled_code, globals(), locals())
```

**Explanation:**
*   `print_message_template`: This function is decorated with `@ast_template`. Its body (`print(message)`) defines the AST pattern. When `message` is passed as an argument, it replaces the placeholder in the AST.
*   `process_data_template`: A new `@ast_template` that demonstrates how to use hygienic variables (`data_var`) within an AST template for assignments and printing.
*   `print_structure`: This `@structure_template` demonstrates two ways to use `print_message_template`:
    *   `print_message_template(f"{prefix}: {msg}")`: Direct call syntax. The arguments are automatically substituted.
    *   `print_message_template.apply(message=f"DEBUG: {msg}")`: Explicit `apply()` method, achieving the same result.
    *   It also shows `gensym` for hygienic variable generation. `temp_var = gensym("data")` creates a unique variable name.
    *   `process_data_template.apply(data_var=temp_var, msg_value=msg)` then uses this hygienic variable within another `ast_template` to ensure name collision avoidance.
*   `generate_print_macro`: This `@macro_template` calls `print_structure` to orchestrate the generation and then splices the resulting AST nodes into the final output.

`@ast_template` provides a very natural and Pythonic way to define and reuse small, self-contained AST patterns, drastically reducing the boilerplate associated with manual AST node construction.
