import ast
import textwrap
from py_ast_templates import (
    macro_template, structure_template, 
    AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK
)
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast
from py_ast_templates.registry import template_registry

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
        nodes2 = print_template("Processing x manually")
        QUASI_QUOTE_BLOCK(nodes2)

# Level 1: Basic meta-macro transformation (preserves QUASI_QUOTE_BLOCK)
@macro_template(auto_transform=True)
def basic_processor():
    with AST_ACCUMULATOR_BLOCK():
        # Meta-macro transforms these to automatic emission calls
        assignment_template("x", 10)
        print_template("Processing x with auto_transform")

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
    print("Example run successfully!")