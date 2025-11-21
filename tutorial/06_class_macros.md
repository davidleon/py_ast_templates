# Tutorial 6: Stateful Macro Classes with `@macro_template_class`

This tutorial delves into `@macro_template_class`, a powerful decorator that allows you to define macros as Python classes. This approach is ideal for scenarios where you need to manage state across multiple steps of AST generation, providing a more organized and object-oriented way to construct complex AST structures.

## `py_ast_templates.macro_template_class`

The `@macro_template_class` decorator transforms a Python class into a macro. Instances of this class can maintain internal state, and their methods (especially the `__call__` method) can be used to generate or influence the generated AST.

**Key Concepts:**
*   **State Management:** Class instances can hold data (e.g., lists, dictionaries, configuration) that accumulates during the macro's execution phase.
*   **Object-Oriented Design:** Encapsulate macro logic and state within a class, promoting reusability and modularity.
*   **`__init__` Method:** Used to initialize the macro's state when an instance is created.
*   **`__call__` Method:** If defined, this method is invoked during macro expansion when the class macro instance is "called" (e.g., `builder("my_list")`). It's responsible for orchestrating the AST generation based on the accumulated state.
*   **Integration with `AST_ACCUMULATOR_BLOCK` and `QUASI_QUOTE_BLOCK`:** The `__call__` method typically uses these constructs to emit the final AST nodes.

**Example: `tutorial/examples/06_class_macro_demo.py`**

```python
import ast
import textwrap
from py_ast_templates import macro_template, macro_template_class, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK, ast_template
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast

@ast_template
def print_list_template(items_list_name):
    """
    AST template to print a list.
    """
    print(f"Items: {items_list_name}")

@macro_template_class
class ListBuilderMacro:
    """
    A class macro that builds a list of items and generates code to print it.
    """
    def __init__(self, initial_item: str = "Start"):
        self.items = [initial_item]

    def add_item(self, item: str):
        self.items.append(item)

    def __call__(self, list_name: str = "my_list"):
        """
        The __call__ method is executed during macro expansion to generate AST.
        """
        with AST_ACCUMULATOR_BLOCK():
            # Create a list assignment
            QUASI_QUOTE_BLOCK(f"{list_name} = {self.items!r}")
            # Print the list using an AST template
            QUASI_QUOTE_BLOCK(print_list_template(list_name))

@macro_template
def generate_list_code():
    """
    Macro to demonstrate using ListBuilderMacro.
    """
    with AST_ACCUMULATOR_BLOCK():
        builder = ListBuilderMacro("Apple")
        builder.add_item("Banana")
        builder.add_item("Cherry")
        
        # Call the class macro instance to generate code
        builder("fruit_list")

        # Another instance
        another_builder = ListBuilderMacro("Carrot")
        another_builder.add_item("Daikon")
        another_builder("veg_list")


if __name__ == "__main__":
    print("--- Expanding 'generate_list_code' ---")
    
    macro_call_source = textwrap.dedent("""
    generate_list_code()
    """)
    
    expander = MacroExpander(global_context=globals(), filepath="06_class_macro_demo.py")
    expanded_code, _ = expander.expand_macros(macro_call_source)
    
    print("\n--- Generated AST ---")
    generated_ast = ast.parse(expanded_code)
    print(ast.dump(generated_ast, indent=4))

    print("\n--- Executing Generated Code ---")
    compiled_code = compile_ast(generated_ast)
    exec_ast(compiled_code, globals(), locals())
```

**Explanation:**
*   `@ast_template def print_list_template(...)`: A simple AST template used to generate a `print` statement for a list.
*   `@macro_template_class class ListBuilderMacro:`: This class is decorated as a class macro.
    *   `__init__(self, initial_item)`: Initializes the `self.items` list, demonstrating how to set up initial state.
    *   `add_item(self, item)`: A regular method that modifies the internal state (`self.items`). This method is called during the macro expansion phase.
    *   `__call__(self, list_name)`: This special method is invoked when an instance of `ListBuilderMacro` is called like a function (e.g., `builder("fruit_list")`). Inside this method, `AST_ACCUMULATOR_BLOCK` and `QUASI_QUOTE_BLOCK` are used to generate the actual AST nodes. It generates an assignment statement for the list and then uses `print_list_template` to generate a print statement.
*   `@macro_template def generate_list_code():`: This is a regular function macro that orchestrates the use of `ListBuilderMacro`.
    *   It creates instances of `ListBuilderMacro` (`builder`, `another_builder`).
    *   It calls methods on these instances (`builder.add_item`) to modify their internal state.
    *   Finally, it "calls" the instances (`builder("fruit_list")`) to trigger the AST generation defined in `ListBuilderMacro.__call__`.

This example clearly demonstrates how `@macro_template_class` allows for stateful macro definitions, where the macro's behavior can be dynamically influenced by its internal state during the macro expansion process.
