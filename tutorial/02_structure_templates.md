# Tutorial 2: Structural Generation with `@structure_template`

This tutorial focuses on `@structure_template`, a powerful decorator for simplifying the generation of complex control-flow AST nodes. It allows you to use standard Python control flow (like `if`/`else` statements) to decide which AST fragments to generate.

## `py_ast_templates.core.structure_template`

The `@structure_template` decorator wraps a function, internally capturing all AST nodes emitted by `QUASI_QUOTE_BLOCK` calls within its body into a temporary, local accumulator. The function must then return the final list of collected AST nodes for external splicing.

**Key Concepts:**
*   **Compile-time Logic:** The logic inside a `@structure_template` function executes at compile-time, allowing dynamic decisions about AST generation.
*   **Local AST Accumulation:** `QUASI_QUOTE_BLOCK` calls within a `@structure_template` are captured locally, not directly into the main macro accumulator.
*   **Return AST List:** The `@structure_template` decorator ensures that the function returns the collected list of AST nodes, which can then be passed to a `QUASI_QUOTE_BLOCK` in a macro.

**Example: `tutorial/examples/02_conditional_block.py`**

```python
from py_ast_templates import structure_template, ast_template, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK, macro_template, gensym
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast
import ast
import textwrap

# Example AST template for common patterns
@ast_template
def conditional_print_template(condition, message):
    if condition:
        print(message)

# AST template for the high threshold logic, demonstrating hygienic variables
@ast_template
def high_threshold_logic(temp_val):
    # Initialize the hygienic variable
    temp_val = None
    
    if temp_val is None:
        print("Threshold exceeded 20!")
    else:
        # This branch won't be executed in this example, but shows usage
        temp_val.log("Warning: Threshold is high")

@structure_template
def make_conditional_block(threshold: int):
    """
    Generates a conditional AST block based on a threshold value.
    This function executes at compile-time.
    """
    if threshold > 20:
        # Generate a complex 'if/else' block using a hygienic variable
        # gensym returns a UniqueName object (e.g., __temp_val_1234abcd__)
        temp_var = gensym("temp_val") 
        
        # Apply the template, substituting 'temp_val' with the unique name
        nodes = high_threshold_logic.apply(temp_val=temp_var)
        
        QUASI_QUOTE_BLOCK(nodes)
    else:
        # Use an AST template for a simpler print statement
        ast_nodes = conditional_print_template.apply(condition=True, message="Threshold is low.")
        QUASI_QUOTE_BLOCK(ast_nodes)

@macro_template
def generate_conditional_macro(value: int):
    """
    A macro that uses make_conditional_block to generate conditional code.
    """
    with AST_ACCUMULATOR_BLOCK():
        # Call the structure template to get a list of AST nodes
        conditional_nodes = make_conditional_block(value)
        # Splice the generated AST nodes into the main accumulator
        QUASI_QUOTE_BLOCK(conditional_nodes)

if __name__ == "__main__":
    print("--- Expanding 'generate_conditional_macro' with value = 25 ---")
    
    # Define the source code containing the macro call
    macro_call_source = textwrap.dedent("""
    generate_conditional_macro(25)
    """)

    # Initialize MacroExpander
    expander = MacroExpander(global_context=globals(), filepath="02_conditional_block.py")
    
    # Expand the macros
    expanded_code, debug_info = expander.expand_macros(macro_call_source)
    
    print("\n--- Generated AST (Threshold > 20) ---")
    generated_ast_high = ast.parse(expanded_code)
    print(ast.dump(generated_ast_high, indent=4))
    
    print("\n--- Executing Generated Code (Threshold > 20) ---")
    compiled_code_high = compile_ast(generated_ast_high)
    exec_ast(compiled_code_high, globals(), locals())

    print("\n" + "="*50 + "\n")

    print("--- Expanding 'generate_conditional_macro' with value = 15 ---")
    macro_call_source_low = textwrap.dedent("""
    generate_conditional_macro(15)
    """)
    expanded_code_low, _ = expander.expand_macros(macro_call_source_low)
    
    print("\n--- Generated AST (Threshold <= 20) ---")
    generated_ast_low = ast.parse(expanded_code_low)
    print(ast.dump(generated_ast_low, indent=4))
    
    print("\n--- Executing Generated Code (Threshold <= 20) ---")
    compiled_code_low = compile_ast(generated_ast_low)
    exec_ast(compiled_code_low, globals(), locals())
```

**Explanation:**
*   `conditional_print_template`: An `@ast_template` (covered in the next tutorial) used here to demonstrate integrating different template types.
*   `high_threshold_logic`: A new `@ast_template` that demonstrates how to use hygienic variables (`temp_val`) within an AST template.
*   `make_conditional_block`: This is our `@structure_template`.
    *   It takes a `threshold` and uses a standard Python `if`/`else` to decide which branch of AST to generate.
    *   Inside the `if` block, `gensym("temp_val")` creates a hygienic variable `temp_var`.
    *   The `high_threshold_logic.apply(temp_val=temp_var)` call applies the AST template, substituting the hygienic variable, and the resulting nodes are then wrapped in `QUASI_QUOTE_BLOCK`.
    *   In the `else` block, `conditional_print_template.apply` is used to generate simpler AST nodes.
    *   The `@structure_template` decorator automatically handles returning these collected nodes.
*   `generate_conditional_macro`: This `@macro_template` calls `make_conditional_block` to obtain the AST nodes and then uses `QUASI_QUOTE_BLOCK(conditional_nodes)` to splice them into the main macro output.

This tutorial demonstrates how `@structure_template` allows you to build complex, conditional AST structures in an intuitive Pythonic way, leveraging standard control flow during the macro expansion phase.
