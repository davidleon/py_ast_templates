import ast
import textwrap
from py_ast_templates import macro_template, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK, ast_template, gensym
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast

# Without hygiene - problematic code
@macro_template
def bad_increment_macro(value: int):
    """
    This macro has a hygiene problem - it uses a fixed variable name 'temp'.
    """
    with AST_ACCUMULATOR_BLOCK():
        # This will create a variable named 'temp' 
        QUASI_QUOTE_BLOCK(f"temp = {value}")
        QUASI_QUOTE_BLOCK("result = temp + 1")
        QUASI_QUOTE_BLOCK("print(f'Incremented: {result}')")

# With hygiene - using gensym
@macro_template  
def good_increment_macro(value: int):
    """
    This macro uses gensym to generate unique variable names, avoiding conflicts.
    """
    with AST_ACCUMULATOR_BLOCK():
        # Generate a unique variable name
        temp_var = gensym("temp")
        
        # Use the unique variable name in the generated code
        QUASI_QUOTE_BLOCK(f"{temp_var.id} = {value}")
        QUASI_QUOTE_BLOCK(f"result = {temp_var.id} + 1") 
        QUASI_QUOTE_BLOCK("print(f'Incremented: {result}')")

# More complex example with loops
@macro_template
def safe_loop_macro(items: list):
    """
    A loop macro that uses gensym to avoid variable capture.
    """
    with AST_ACCUMULATOR_BLOCK():
        # Generate unique variable names for the loop
        loop_var = gensym("item") 
        counter_var = gensym("counter")
        
        # Generate the loop using unique variable names
        QUASI_QUOTE_BLOCK(f"""
{counter_var.id} = 0
for {loop_var.id} in {items}:
    print(f"Item {{ {counter_var.id} }}: {{ {loop_var.id} }}")
    {counter_var.id} += 1
        """)

if __name__ == "__main__":
    print("--- Demonstrating Hygiene with Gensym ---")
    
    # Test without hygiene first (this can cause problems)
    print("\n1. Code that might cause variable capture:")
    macro_call_source_bad = textwrap.dedent("""
    temp = 42  # This variable might conflict with macro-generated 'temp'
    bad_increment_macro(5)
    print(f'Original temp value: {temp}')
    """)
    
    expander1 = MacroExpander(global_context=globals(), filepath="04a_hygiene_demo.py")
    expanded_code_bad, _ = expander1.expand_macros(macro_call_source_bad)
    print(expanded_code_bad)
    
    print("\n2. Code with proper hygiene using gensym:")
    macro_call_source_good = textwrap.dedent("""
    temp = 42  # This variable is safe from macro interference
    good_increment_macro(5)
    print(f'Original temp value: {temp}')
    """)
    
    expander2 = MacroExpander(global_context=globals(), filepath="04a_hygiene_demo.py")
    expanded_code_good, _ = expander2.expand_macros(macro_call_source_good)
    print(expanded_code_good)
    
    print("\n3. Testing the generated safe loop:")
    macro_call_source_loop = textwrap.dedent("""
    safe_loop_macro(['apple', 'banana', 'cherry'])
    """)
    
    expander3 = MacroExpander(global_context=globals(), filepath="04a_hygiene_demo.py")
    expanded_code_loop, _ = expander3.expand_macros(macro_call_source_loop)
    print(expanded_code_loop)
    
    print("\n4. Executing safe loop code:")
    try:
        compiled_code = compile(expanded_code_loop, "<generated>", 'exec')
        local_vars = {}
        exec(compiled_code, globals(), local_vars)
        
        # Test the generated function if it exists
        if 'get_user_profile' in local_vars:
            print("Generated function available: get_user_profile")
            # Example call would go here
    except Exception as e:
        print(f"Error executing generated code: {e}")
    
    print("Example run successfully!")