# Tutorial 4: Direct AST Quoting with `quasi_quote_literal`

This tutorial introduces `quasi_quote_literal`, a crucial feature for directly capturing code as AST data, especially when dealing with code that is difficult to introspect at runtime (like nested functions). It provides an explicit way to tell the macro system to treat a block of code as raw source for AST parsing, rather than executing it.

## `py_ast_templates.core.quasi_quote_literal`

The `quasi_quote_literal` context manager forces the `MacroExpander` to treat the enclosed code block as raw source code for AST parsing, rather than executing it. The parsed AST nodes are then assigned to the target variable specified in the `with` statement.

**Key Concepts:**
*   **Bypasses Runtime Introspection:** Solves issues where `inspect.getsource()` might fail (e.g., for nested functions or dynamically generated code), ensuring reliable AST capture.
*   **Compile-time AST Assignment:** The `MacroExpander` processes `quasi_quote_literal` blocks *before* Python execution. It parses the AST of the block's body and assigns the resulting list of AST nodes to the variable specified in the `with ... as` clause.
*   **Explicit Code-as-Data:** Provides a clear and explicit mechanism for macro authors to define code that should be treated as data for generation.

**Example: `tutorial/examples/04_quoted_code.py`**

```python
import ast
import textwrap
from py_ast_templates import macro_template, quasi_quote_literal, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast

@macro_template
def my_macro_with_quoted_code():
    """
    Demonstrates capturing AST using quasi_quote_literal.
    """
    with AST_ACCUMULATOR_BLOCK():
        # 1. Capture the AST of a nested function directly
        with quasi_quote_literal() as nested_func_ast_nodes:
            def _nested_helper(arg1, arg2):
                result = arg1 + arg2
                return result

        # nested_func_ast_nodes is now a list of AST nodes representing `_nested_helper`
        # This list can be spliced into the main AST accumulator.
        # print("Splicing nested function definition...")
        QUASI_QUOTE_BLOCK(nested_func_ast_nodes)

        # 2. Capture other AST fragments, like an expression
        with quasi_quote_literal() as expression_ast:
            value = 1 + 2 * 3
            print(f"Calculated value: {value}")

        # expression_ast will contain the AST for `value = 1 + 2 * 3` and the print statement
        # print("Splicing expression and print statement...")
        QUASI_QUOTE_BLOCK(expression_ast)

        # 3. Capture a simple statement
        with quasi_quote_literal() as simple_statement_ast:
            print("This is a simple quoted statement.")
        
        # print("Splicing simple statement...")
        QUASI_QUOTE_BLOCK(simple_statement_ast)


if __name__ == "__main__":
    print("--- Expanding 'my_macro_with_quoted_code' ---")
    
    macro_call_source = textwrap.dedent("""
    my_macro_with_quoted_code()
    """)
    
    expander = MacroExpander(global_context=globals(), filepath="04_quoted_code.py")
    expanded_code, _ = expander.expand_macros(macro_call_source)
    
    print("\n--- Generated AST ---")
    generated_ast = ast.parse(expanded_code)
    print(ast.dump(generated_ast, indent=4))

    print("\n--- Executing Generated Code ---")
    compiled_code = compile_ast(generated_ast)
    exec_ast(compiled_code, globals(), locals())
```

**Explanation:**
*   `with quasi_quote_literal() as nested_func_ast_nodes:`: This block tells the `MacroExpander` to parse the code inside it (`def _nested_helper(...)`) as AST and assign the resulting list of AST nodes to `nested_func_ast_nodes`. This happens *before* any Python execution of the macro function. The `as` keyword is crucial here to assign the captured AST nodes to the variable.
*   `QUASI_QUOTE_BLOCK(nested_func_ast_nodes)`: The captured AST nodes for `_nested_helper` are then spliced into the macro's output.
*   The same principle applies to `expression_ast` and `simple_statement_ast`, demonstrating how to capture various types of code fragments as AST data.
*   The `exec_ast(compiled_code, globals(), locals())` call now explicitly passes the global and local execution contexts, which is important for the generated code to function correctly.
