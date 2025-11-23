# Tutorial 0: Getting Started with AST Templates - Core Concepts

Welcome to `py_ast_templates`! This tutorial introduces the fundamental concepts of AST (Abstract Syntax Tree) template programming. Understanding these concepts is crucial for using the library effectively.

## What is an AST?

An Abstract Syntax Tree (AST) is a tree representation of the syntactic structure of source code. Each node in the tree represents a construct occurring in the source code.

For example, the Python code `x = 1 + 2` becomes:
```
Assign(
  targets=[Name(id='x', ctx=Store())],
  value=BinOp(
    left=Constant(value=1),
    op=Add(),
    right=Constant(value=2)
  )
)
```

## Key Concepts

### 1. AST Templates (`@ast_template`)
AST templates let you write regular Python code that gets converted to AST nodes. Instead of manually building AST node objects, you write familiar Python code.

### 2. Accumulator Pattern (`AST_ACCUMULATOR_BLOCK` and `QUASI_QUOTE_BLOCK`)
The accumulator pattern is how we collect and emit generated AST nodes:
- `AST_ACCUMULATOR_BLOCK()`: Creates a scope where AST nodes can be collected
- `QUASI_QUOTE_BLOCK()`: Splices generated AST nodes into the accumulator

### 3. Macro Functions (`@macro_template`) 
Macros orchestrate the generation of code, calling templates and organizing the output.

## Complete Example

**Example: `tutorial/examples/00_simple_ast_template_demo.py`**

```python
import ast
import textwrap
from py_ast_templates import macro_template, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK, ast_template
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast

@ast_template
def generate_greeting(name: str):
    print(f"Hello, {name}!")
    message = f"Welcome, {name}!"
    print(message)


@ast_template
def generate_calculation(x: int, y: int):
    result = x + y
    print(f"The result is {result}")

@macro_template
def simple_ast_template_demo(user_name: str, num1: int, num2: int):
    """
    Simple macro demonstrating the use of AST templates.
    """
    with AST_ACCUMULATOR_BLOCK():
        # Use the ast_template directly - this generates AST nodes
        greeting_nodes = generate_greeting(user_name)
        QUASI_QUOTE_BLOCK(greeting_nodes)

        # Use another ast_template
        calculation_nodes = generate_calculation(num1, num2)
        QUASI_QUOTE_BLOCK(calculation_nodes)

if __name__ == "__main__":
    print("--- Expanding 'simple_ast_template_demo' ---")
    
    macro_call_source = textwrap.dedent("""
    simple_ast_template_demo("Alice", 10, 5)
    """ ) 
    
    expander = MacroExpander(global_context=globals(), filepath="00_simple_ast_template_demo.py")
    expanded_code, _ = expander.expand_macros(macro_call_source)
    
    print("\n--- Generated AST ---")
    generated_ast = ast.parse(expanded_code)
    print(ast.dump(generated_ast, indent=4))

    print("\n--- Executing Generated Code ---")
    compiled_code = compile_ast(generated_ast)
    exec_ast(compiled_code, globals(), locals())
    print("Example run successfully!")
```

**Step-by-step explanation:**
1. `@ast_template` captures the function body as a template
2. Parameters like `name: str` become placeholders for substitution
3. `@macro_template` orchestrates the code generation process
4. `with AST_ACCUMULATOR_BLOCK():` creates the output context
5. Template calls generate AST nodes
6. `QUASI_QUOTE_BLOCK()` adds generated nodes to the output

**Explanation:**
*   `@ast_template def generate_greeting(name: str):` This function is decorated with `@ast_template`. Its body (`print(f"Hello, {name}!")`, `message = f"Welcome, {name}!"`, `print(message)`) defines the AST pattern. When `name` is passed as an argument, it replaces the placeholder in the AST.
*   `generate_calculation`: Another `@ast_template` that demonstrates how to generate a calculation with parameters.
*   `@macro_template def simple_ast_template_demo(...)`: This is a macro that orchestrates the generation of AST nodes.
*   `with AST_ACCUMULATOR_BLOCK():`: This context manager creates a scope where AST nodes can be accumulated.
*   `greeting_nodes = generate_greeting(user_name)`: Calling the AST template returns AST nodes with the parameter substituted.
*   `QUASI_QUOTE_BLOCK(greeting_nodes)`: This splices the generated AST nodes into the final output.

## Why Use AST Templates?

AST templates provide several advantages:
- **Safety**: Generated code is syntactically valid by construction
- **Performance**: Code generation happens at compile time
- **Flexibility**: Complex patterns can be abstracted into templates
- **Debuggability**: Generated code can be inspected and debugged

Now you're ready to explore the more advanced features in the following tutorials!

This tutorial demonstrates the core concept: write regular Python code with `@ast_template`, then call these templates from your macros to generate code automatically. It's the simplest and most intuitive entry point to AST template programming.