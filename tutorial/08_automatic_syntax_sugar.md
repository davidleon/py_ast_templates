# Tutorial 8: Automatic Syntax Sugar with `auto_transform=True`

This tutorial introduces a powerful feature that simplifies macro development: automatic syntax sugar. By setting `auto_transform=True` on your `@macro_template` functions, calls to `@structure_template` functions within that macro will be automatically transformed into `QUASI_QUOTE_BLOCK` emissions. This significantly reduces boilerplate and makes your macro logic cleaner and more readable.

## `auto_transform=True` in `@macro_template`

When `auto_transform=True` is applied to a `@macro_template`, the `MacroExpander` intercepts calls to `@structure_template` functions within that macro's `AST_ACCUMULATOR_BLOCK`. Instead of requiring you to explicitly write `nodes = my_structure_template(...); QUASI_QUOTE_BLOCK(nodes)`, the system automatically performs this transformation for you.

**Key Features:**
*   **Reduced Boilerplate:** No need for explicit `nodes = ...; QUASI_QUOTE_BLOCK(nodes)` for every structure template call.
*   **Cleaner Macro Logic:** Macro functions become more concise and focused on the high-level flow.
*   **Enhanced Readability:** The macro code looks more like regular Python, improving understanding.
*   **Applies to `@structure_template` Calls:** This feature specifically targets calls to functions decorated with `@structure_template`.

**Example: `tutorial/examples/08_automatic_syntax_sugar_demo.py`**

```python
import ast
import textwrap
from py_ast_templates import macro_template, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK, structure_template
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast

@structure_template
def print_message_structure(message: str):
    """
    A structure template to generate a print statement.
    """
    print_ast = ast.Expr(value=ast.Call(
        func=ast.Name(id='print', ctx=ast.Load()),
        args=[ast.Constant(value=message)],
        keywords=[]
    ))
    return [print_ast]

@structure_template
def assign_value_structure(var_name: str, value: int):
    """
    A structure template to generate an assignment statement.
    """
    assign_ast = ast.Assign(
        targets=[ast.Name(id=var_name, ctx=ast.Store())],
        value=ast.Constant(value=value)
    )
    return [assign_ast]

@macro_template(auto_transform=True)
def auto_sugar_macro(name: str, initial_value: int):
    """
    Macro demonstrating automatic syntax sugar.
    Calls to structure templates within this macro will be automatically
    transformed into QUASI_QUOTE_BLOCK emissions.
    """
    with AST_ACCUMULATOR_BLOCK():
        # These calls will be automatically transformed by MacroExpander
        # to: nodes = print_message_structure(...); QUASI_QUOTE_BLOCK(nodes)
        print_message_structure(f"Starting process for {name}")
        assign_value_structure("counter", initial_value)
        print_message_structure(f"Counter initialized to {initial_value}")
        assign_value_structure("double_value", initial_value * 2)
        print_message_structure(f"Double value calculated: {initial_value * 2}")

if __name__ == "__main__":
    # Register structure templates and the macro
    from py_ast_templates.registry import template_registry
    template_registry.register_template("print_message_structure", print_message_structure)
    template_registry.register_template("assign_value_structure", assign_value_structure)
    template_registry.register_template("auto_sugar_macro", auto_sugar_macro)
    
    print("--- Expanding 'auto_sugar_macro' ---")
    
    macro_call_source = textwrap.dedent("""
    auto_sugar_macro("ProcessorA", 10)
    """)
    
    expander = MacroExpander(global_context=globals(), filepath="08_automatic_syntax_sugar_demo.py")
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
*   `@structure_template def print_message_structure(...)`: A standard structure template that returns a list containing an `ast.Expr` node for a print statement.
*   `@structure_template def assign_value_structure(...)`: A standard structure template that returns a list containing an `ast.Assign` node.
*   `@macro_template(auto_transform=True) def auto_sugar_macro(...)`: This is the key. Because `auto_transform=True` is set, when `print_message_structure(...)` or `assign_value_structure(...)` are called inside `auto_sugar_macro`'s `AST_ACCUMULATOR_BLOCK`, the `MacroExpander` automatically intercepts these calls. It executes the structure template, gets the returned AST nodes, and then implicitly wraps them in a `QUASI_QUOTE_BLOCK` call to emit them into the accumulator.
*   Notice that within `auto_sugar_macro`, there are no explicit `QUASI_QUOTE_BLOCK` calls for the structure template results. The `auto_transform=True` handles this for you.

This feature allows you to write macro logic that is much closer to regular Python code, making it easier to read, write, and maintain, especially when composing many structure templates.