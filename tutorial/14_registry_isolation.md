# Tutorial 14: Registry System - Isolated Environments and Advanced Features

The registry system provides isolated macro environments for testing, modularity, and advanced macro management. This enables creating completely separate macro universes that don't interfere with each other.

## Key Concepts

**Registry System** features:
- Isolated macro environments for testing
- Modular macro organization
- Registry backup/restore capabilities
- Context-based registry switching

## Basic Registry Isolation

**Example: `tutorial/examples/14_registry_isolation_demo.py`**

```python
import ast
import textwrap
from py_ast_templates import (
    macro_template, structure_template, 
    AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK
)
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.registry import (
    create_isolated_registry, template_registry,
    registry_context, get_current_module_registry
)
from py_ast_templates.compiler import compile_ast, exec_ast

# Create isolated registries for different modules
math_registry = create_isolated_registry("math_operations")
string_registry = create_isolated_registry("string_operations")

# Define macros in the math registry
with registry_context(math_registry):
    @macro_template
    def math_calculation(x, y):
        with AST_ACCUMULATOR_BLOCK():
            # Use structure templates within this registry
            QUASI_QUOTE_BLOCK(f"result = {x} + {y}")
            QUASI_QUOTE_BLOCK("print(f'Math result: {result}')")

# Define macros in the string registry
with registry_context(string_registry):
    @macro_template  
    def string_operation(text):
        with AST_ACCUMULATOR_BLOCK():
            QUASI_QUOTE_BLOCK(f"processed = {text}.upper()")
            QUASI_QUOTE_BLOCK("print(f'String result: {processed}')")

# Example of using the isolated registries
if __name__ == "__main__":
    print("--- Math Registry Demo ---")
    
    # Use math registry
    with registry_context(math_registry):
        macro_call_source = textwrap.dedent("""
        math_calculation(10, 5)
        """)
        
        expander = MacroExpander(global_context=globals(), filepath="14_registry_isolation_demo.py")
        expanded_code, _ = expander.expand_macros(macro_call_source)
        
        print("Generated code:")
        print(expanded_code)
        
        print("\n--- Executing Generated Code ---")
        try:
            compiled_code = compile(expanded_code, "<generated>", 'exec')
            exec(compiled_code, globals(), locals())
        except Exception as e:
            print(f"Error: {e}")
    
    print("\n" + "="*50)
    print("--- String Registry Demo ---")
    
    # Use string registry
    with registry_context(string_registry):
        macro_call_source = textwrap.dedent("""
        string_operation('hello world')
        """)
        
        expander = MacroExpander(global_context=globals(), filepath="14_registry_isolation_demo.py")
        expanded_code, _ = expander.expand_macros(macro_call_source)
        
        print("Generated code:")
        print(expanded_code)
        
        print("\n--- Executing Generated Code ---")
        try:
            compiled_code = compile(expanded_code, "<generated>", 'exec')
            exec(compiled_code, globals(), locals())
        except Exception as e:
            print(f"Error: {e}")
    
    print("\n" + "="*50)
    print("--- Registry Isolation Verification ---")
    
    # Try to use math macro in string registry context (should fail)
    with registry_context(string_registry):
        try:
            macro_call_source = textwrap.dedent("""
            math_calculation(1, 2)  # This should fail - math_calculation not in string registry
            """)
            
            expander = MacroExpander(global_context=globals(), filepath="14_registry_isolation_demo.py")
            expanded_code, _ = expander.expand_macros(macro_call_source)
            print("ERROR: This should have failed!")
        except Exception as e:
            print(f"Expected error (math_calculation not found in string registry): {type(e).__name__}")
    
    print("Registry isolation demo completed successfully!")
```

**Explanation:**
* `create_isolated_registry("name")`: Creates a new isolated registry
* `registry_context(registry)`: Context manager to switch to a specific registry
* Macros registered in one registry are isolated from others
* Perfect for testing and modular development

## Advanced Registry Features

The registry system provides:
- **Complete Isolation**: Macros in different registries cannot interfere with each other
- **Testing Support**: Create test-specific registries without affecting global state
- **Modularity**: Organize macros by functionality or module
- **Backup/Restore**: Save and restore registry states

Registry isolation is crucial for:
- Testing macros in clean environments
- Modular macro libraries
- Preventing naming conflicts in large projects
- Safe macro experimentation