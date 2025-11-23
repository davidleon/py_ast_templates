import ast
import textwrap
from py_ast_templates import (
    macro_template, structure_template, 
    AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK
)
from py_ast_templates.transformer import ContextSplicer
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast
from py_ast_templates.hygiene import gensym

# Context splicer helps with variable substitution in generated code
# It's primarily used internally by the system but can be used directly

@structure_template
def loop_with_counter_template(items_list):
    """Generate a loop with a counter variable."""
    import ast
    
    # Generate unique variable names to prevent conflicts
    counter_var = gensym("counter")
    item_var = gensym("item")
    
    # Create the loop using unique variable names
    loop_code = ast.parse(f"""
{counter_var.id} = 0
for {item_var.id} in {items_list}:
    print(f"Item {{ {counter_var.id} }}: {{ {item_var.id} }}")
    {counter_var.id} += 1
""").body
    
    QUASI_QUOTE_BLOCK(loop_code)

@macro_template
def safe_loop_macro(items):
    """Generate a safe loop that won't interfere with surrounding variables."""
    with AST_ACCUMULATOR_BLOCK():
        QUASI_QUOTE_BLOCK(loop_with_counter_template(items))

if __name__ == "__main__":
    print("--- Context Splicer Demo ---")
    
    # Test with a variable that might conflict with generated code
    macro_call_source = textwrap.dedent("""
    counter = "I should not be affected by the generated loop"
    safe_loop_macro(['apple', 'banana', 'cherry'])
    print("Original counter value:", counter)
    """)
    
    expander = MacroExpander(global_context=globals(), filepath="13_context_splicer_demo.py")
    expanded_code, _ = expander.expand_macros(macro_call_source)
    
    print("Generated code (notice unique variable names):")
    print(expanded_code)
    
    print("\n--- Executing Generated Code ---")
    try:
        compiled_code = compile(expanded_code, "<generated>", 'exec')
        local_vars = {'counter': "I should not be affected by the generated loop"}
        exec(compiled_code, globals(), local_vars)
        print(f"Original counter after execution: {local_vars['counter']}")
    except Exception as e:
        print(f"Error: {e}")
    
    print("Context splicer demo completed successfully!")
    print("Example run successfully!")
