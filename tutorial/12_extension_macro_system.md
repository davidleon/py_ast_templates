# Tutorial 12: Extension Macro System - Advanced Transformations

The extension macro system allows you to create powerful transformations that modify macro ASTs at compile time, enabling template-driven code generation and cross-cutting concerns.

## Key Concepts

**Extension Macros** are transformations that:
- Apply to all registered macros automatically
- Can modify macro ASTs before execution
- Support priority-based application order
- Enable cross-cutting concerns like logging, validation, or instrumentation

## Basic Extension Macro

**Example: `tutorial/examples/12_extension_macro_demo.py`**

```python
import ast
import textwrap
from py_ast_templates import (
    macro_template, structure_template, 
    AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK,
    macro_extension, generic_macro_extension
)
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast

# Define basic structure templates
@structure_template
def assignment_template(var_name, value):
    """Generate an assignment statement."""
    import ast
    QUASI_QUOTE_BLOCK(ast.Assign(
        targets=[ast.Name(id=var_name, ctx=ast.Store())],
        value=ast.Constant(value=value)
    ))

@structure_template
def print_template(message):
    """Generate a print statement."""
    import ast
    QUASI_QUOTE_BLOCK(ast.Expr(
        value=ast.Call(
            func=ast.Name(id='print', ctx=ast.Load()),
            args=[ast.Constant(value=message)],
            keywords=[]
        )
    ))

# Extension macros work by transforming AST nodes during macro expansion
# This example demonstrates how the extension macro system works
@macro_template
def simple_example():
    with AST_ACCUMULATOR_BLOCK():
        # We'll call the assignment template
        nodes = assignment_template("x", 42)
        QUASI_QUOTE_BLOCK(nodes)
        nodes2 = print_template("Processing complete")
        QUASI_QUOTE_BLOCK(nodes2)

if __name__ == "__main__":
    print("--- Extension Macro Demo ---")
    
    macro_call_source = textwrap.dedent("""
    simple_example()
    """)
    
    expander = MacroExpander(global_context=globals(), filepath="12_extension_macro_demo.py")
    expanded_code, _ = expander.expand_macros(macro_call_source)
    
    print("Generated code:")
    print(expanded_code)
    
    print("\n--- Executing Generated Code ---")
    try:
        compiled_code = compile(expanded_code, "<generated>", 'exec')
        exec(compiled_code, globals(), locals())
    except Exception as e:
        print(f"Error: {e}")
    
    print("Extension macro demo completed successfully!")
```

**Explanation:**
* Extension macros can transform macro ASTs during the compilation process
* Generic extension macros like `@generic_macro_extension` can modify any AST node types based on conditions
* Priority parameter determines application order (higher priority applied first)

## Advanced Extension Usage

Extension macros provide:
- **Automatic transformation** of macro ASTs at registration time
- **Priority-based application** order for complex transformations
- **Template-driven code generation** capabilities
- **Clean separation** between core logic and cross-cutting concerns

The extension system allows you to add functionality like logging, validation, instrumentation, or debugging to all macros without modifying their source code.