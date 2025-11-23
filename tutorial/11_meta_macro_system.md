# Tutorial 11: Meta-Macro System - Automatic Boilerplate Elimination

The meta-macro system is a sophisticated feature of py_ast_templates that enables automatic boilerplate elimination with `@macro_template(auto_transform=True)`. This allows structure template calls to be automatically transformed into QUASI_QUOTE_BLOCK emissions without explicit boilerplate, but requires proper setup.

## Key Concepts

**Meta-Macros** are transformations that occur at the AST level before macro execution. They can:
- Automatically convert structure template calls to emission calls
- Add cross-cutting concerns like logging or validation
- Enable extensible transformation frameworks

## Basic Example

**Example: `tutorial/examples/11_meta_macro_demo.py`**

```python
import ast
import textwrap
from py_ast_templates import (
    macro_template, structure_template, 
    AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK
)
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast

# Structure templates for different operations
@structure_template
def assignment_template(var_name, value):
    """Generate an assignment statement."""
    import ast
    QUASI_QUOTE_BLOCK(ast.Assign(
        targets=[ast.Name(id=var_name, ctx=ast.Store())],
        value=ast.Constant(value=value)
    ))

# Register the structure template so it works with auto_transform
from py_ast_templates.registry import template_registry
template_registry.register_template("assignment_template", assignment_template)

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

# Register the structure template so it works with auto_transform
template_registry.register_template("print_template", print_template)

# Basic macro without auto_transform first to show the difference
@macro_template
def basic_manual_macro():
    with AST_ACCUMULATOR_BLOCK():
        nodes1 = assignment_template("x", 10)
        QUASI_QUOTE_BLOCK(nodes1)
        nodes2 = print_template("Processing x")
        QUASI_QUOTE_BLOCK(nodes2)

# Level 1: Basic meta-macro transformation (preserves QUASI_QUOTE_BLOCK)
@macro_template(auto_transform=True)
def basic_processor():
    with AST_ACCUMULATOR_BLOCK():
        # Meta-macro transforms these to automatic emission calls
        assignment_template("x", 10)
        print_template("Processing x")

# Level 2: Extended meta-macro with logging behavior
@macro_template(auto_transform=True) 
def logging_processor():
    with AST_ACCUMULATOR_BLOCK():
        # Same structure calls, but this meta-macro adds logging
        print_template("=== START LOGGING ===")
        assignment_template("x", 20)
        print_template("Processing x with logging")
        print_template("=== END LOGGING ===")

if __name__ == "__main__":
    print("--- Manual Macro (for comparison) ---")
    
    macro_call_source1 = textwrap.dedent("""
    basic_manual_macro()
    """)
    
    expander1 = MacroExpander(global_context=globals(), filepath="11_meta_macro_demo.py")
    expanded_code1, _ = expander1.expand_macros(macro_call_source1)
    
    print("Generated code (manual):")
    print(expanded_code1)
    
    print("\n--- Executing Generated Code ---")
    try:
        compiled_code1 = compile(expanded_code1, "<generated>", 'exec')
        exec(compiled_code1, globals(), locals())
    except Exception as e:
        print(f"Error: {e}")
    
    print("\n" + "="*50)
    print("--- Basic Processor with auto_transform ---")
    
    macro_call_source2 = textwrap.dedent("""
    basic_processor()
    """)
    
    expander2 = MacroExpander(global_context=globals(), filepath="11_meta_macro_demo.py")
    expanded_code2, _ = expander2.expand_macros(macro_call_source2)
    
    print("Generated code (auto_transform):")
    print(expanded_code2)
    
    print("\n--- Executing Generated Code ---")
    try:
        compiled_code2 = compile(expanded_code2, "<generated>", 'exec')
        exec(compiled_code2, globals(), locals())
    except Exception as e:
        print(f"Error: {e}")
    
    print("\n" + "="*50)
    print("--- Logging Processor with auto_transform ---")
    
    macro_call_source3 = textwrap.dedent("""
    logging_processor()
    """)
    
    expander3 = MacroExpander(global_context=globals(), filepath="11_meta_macro_demo.py")
    expanded_code3, _ = expander3.expand_macros(macro_call_source3)
    
    print("Generated code (logging with auto_transform):")
    print(expanded_code3)
    
    print("\n--- Executing Generated Code ---")
    try:
        compiled_code3 = compile(expanded_code3, "<generated>", 'exec')
        exec(compiled_code3, globals(), locals())
    except Exception as e:
        print(f"Error: {e}")
    
    print("Meta-macro demo completed successfully!")
```

**Explanation:**
* `@macro_template(auto_transform=True)`: Enables automatic transformation of structure template calls
* The system automatically converts `assignment_template("x", 10)` to `_auto_emit_structure_template(assignment_template, "x", 10)` 
* This eliminates the need for explicit `QUASI_QUOTE_BLOCK` calls
* The meta-macro system preserves semantics while reducing boilerplate

## Advanced Meta-Macro Transformation

The meta-macro system enables:
- **Extensible transformations**: Different meta-macros can add different behaviors
- **Preserved semantics**: `QUASI_QUOTE_BLOCK` calls remain for runtime control
- **Composable extensions**: Multiple meta-macro layers can be combined
- **Clean source code**: No repetitive boilerplate in the original macro definitions

This transforms the programming model from:
```python
# Before meta-macros
with AST_ACCUMULATOR_BLOCK():
    nodes = my_template("arg")
    QUASI_QUOTE_BLOCK(nodes)
```

To:
```python
# With meta-macros
with AST_ACCUMULATOR_BLOCK():
    my_template("arg")  # Automatically emitted!
```

The meta-macro system is a powerful tool for creating clean, maintainable macro code that automatically handles the emission of generated AST nodes.