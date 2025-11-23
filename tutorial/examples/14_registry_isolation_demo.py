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
            QUASI_QUOTE_BLOCK(f"processed = {repr(text)}.upper()")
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
    
    # Try to use math macro in string registry context (should fail to expand)
    with registry_context(string_registry):
        original_source = textwrap.dedent("""
        math_calculation(1, 2)  # This should not be expanded - math_calculation not in string registry
        """).strip()
        
        expander = MacroExpander(global_context=globals(), filepath="14_registry_isolation_demo.py")
        expanded_code, _ = expander.expand_macros(original_source)
        
        # The macro should not be found in the string registry, so the result should be the same function call
        # Since the macro expander leaves unrecognized function calls unchanged, we check if the function call is there
        expanded_clean = expanded_code.strip()
        if "math_calculation(1, 2)" in expanded_clean and not ("result =" in expanded_clean):
            print("SUCCESS: math_calculation macro not found in string registry (isolation working correctly)")
        else:
            print("ERROR: math_calculation should not be expanded in string registry.")
            print(f"Expanded code: {expanded_clean}")
    
    print("Registry isolation demo completed successfully!")
    print("Example run successfully!")