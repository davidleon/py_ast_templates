# Tutorial 15: Advanced Core Features - Placeholders and Literal Quoting

This tutorial covers advanced core features including Placeholder types and literal_quote functionality that provide fine-grained control over template parameterization and AST generation.

## Key Concepts

**Placeholder Types** allow for advanced parameter substitution with type information and default values.

**literal_quote** provides direct conversion of Python objects to AST nodes without complex processing.

## Placeholder Types

**Example: `tutorial/examples/15_advanced_core_features.py`**

```python
import ast
import textwrap
from py_ast_templates import (
    macro_template, ast_template, structure_template,
    AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK,
    literal_quote
)
from py_ast_templates.core import Placeholder
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast

# Using Placeholder types for advanced parameterization
@ast_template
def advanced_template(
    name: Placeholder[str], 
    count: Placeholder[int], 
    items: Placeholder[list] = [1, 2, 3]  # Default value
):
    """
    Template using Placeholder types with type hints and defaults.
    """
    print(f"Processing {name} with count {count}")
    for i in range(count):
        print(f"Item {i}: {items[i] if i < len(items) else 'default'}")

# Example using literal_quote for direct AST conversion
@macro_template
def literal_quote_demo():
    """
    Demonstrate literal_quote functionality for direct object to AST conversion.
    """
    with AST_ACCUMULATOR_BLOCK():
        # literal_quote directly converts Python objects to AST nodes
        data_ast = literal_quote([1, 2, 3, 4, 5])
        QUASI_QUOTE_BLOCK(ast.Assign(
            targets=[ast.Name(id='my_list', ctx=ast.Store())],
            value=data_ast
        ))
        
        # literal_quote with a string
        str_ast = literal_quote("Hello, literal_quote!")
        QUASI_QUOTE_BLOCK(ast.Assign(
            targets=[ast.Name(id='my_string', ctx=ast.Store())],
            value=str_ast
        ))
        
        # literal_quote with a dictionary
        dict_ast = literal_quote({"key1": "value1", "key2": 42})
        QUASI_QUOTE_BLOCK(ast.Assign(
            targets=[ast.Name(id='my_dict', ctx=ast.Store())],
            value=dict_ast
        ))

# Combining advanced features
@macro_template
def combined_features_demo(name: str, count: int):
    """
    Combine Placeholder types with other advanced features.
    """
    with AST_ACCUMULATOR_BLOCK():
        # Use the advanced template with specific values
        template_nodes = advanced_template.apply(name=name, count=count, items=[10, 20, 30])
        QUASI_QUOTE_BLOCK(template_nodes)
        
        # Use literal_quote for hardcoded data
        hardcoded_data = literal_quote([name] * count)
        QUASI_QUOTE_BLOCK(ast.Assign(
            targets=[ast.Name(id='repeated_items', ctx=ast.Store())],
            value=hardcoded_data
        ))

if __name__ == "__main__":
    print("--- Literal Quote Demo ---")
    
    macro_call_source1 = textwrap.dedent("""
    literal_quote_demo()
    """)
    
    expander1 = MacroExpander(global_context=globals(), filepath="15_advanced_core_features.py")
    expanded_code1, _ = expander1.expand_macros(macro_call_source1)
    
    print("Generated code from literal_quote:")
    print(expanded_code1)
    
    print("\n--- Executing Generated Code ---")
    try:
        compiled_code1 = compile(expanded_code1, "<generated>", 'exec')
        exec(compiled_code1, globals(), locals())
    except Exception as e:
        print(f"Error: {e}")
    
    print("\n" + "="*50)
    print("--- Combined Features Demo ---")
    
    macro_call_source2 = textwrap.dedent("""
    combined_features_demo("TestUser", 3)
    """)
    
    expander2 = MacroExpander(global_context=globals(), filepath="15_advanced_core_features.py")
    expanded_code2, _ = expander2.expand_macros(macro_call_source2)
    
    print("Generated code from combined features:")
    print(expanded_code2)
    
    print("\n--- Executing Generated Code ---")
    try:
        compiled_code2 = compile(expanded_code2, "<generated>", 'exec')
        exec(compiled_code2, globals(), locals())
    except Exception as e:
        print(f"Error: {e}")
    
    print("Advanced core features demo completed successfully!")
```

**Explanation:**
* `Placeholder[str]`, `Placeholder[int]`: Type-hinted placeholders with runtime type information
* Default values can be provided for Placeholder parameters
* `literal_quote(obj)`: Directly converts Python objects to AST nodes without complex processing
* Combines advanced features for more sophisticated template generation

## Advanced Usage

**Placeholder Benefits:**
- Provides type information for better error checking
- Supports default values
- Enables more sophisticated parameter validation

**literal_quote Benefits:**
- Direct object-to-AST conversion
- No function introspection required
- Handles simple values efficiently

These advanced core features provide fine-grained control over template parameterization and enable more sophisticated code generation patterns.