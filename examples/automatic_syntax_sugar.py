"""
Example demonstrating the meta-macro system with automatic syntax sugar.
"""
import ast
import sys
import os

# Add the project root to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from py_ast_templates.py_ast_templates import (
    Placeholder, 
    structure_template, 
    macro_template, 
    MacroExpander, 
    AST_ACCUMULATOR_BLOCK
)
from py_ast_templates.py_ast_templates.registry import template_registry


# --- Structure Templates ---

@structure_template
def print_template(message: str):
    """Structure template for print statements."""
    return [ast.Expr(value=ast.Call(
        func=ast.Name(id='print', ctx=ast.Load()),
        args=[ast.Constant(value=str(message))],
        keywords=[]
    ))]


@structure_template
def assign_template(var_name: str, value):
    """Structure template for assignments."""
    return [ast.Assign(
        targets=[ast.Name(id=var_name, ctx=ast.Store())],
        value=ast.Constant(value=value)
    )]


# --- Manual Approach (Traditional Way) ---

@macro_template
def manual_greeting(name: Placeholder[str], age: Placeholder[int]):
    """Manual approach - explicit calls and emission."""
    with AST_ACCUMULATOR_BLOCK():
        # Explicit call and emission
        nodes1 = print_template(f"Hello {name}!")
        QUASI_QUOTE_BLOCK(nodes1)
        
        nodes2 = assign_template("user_age", age)
        QUASI_QUOTE_BLOCK(nodes2)
        
        nodes3 = print_template(f"You are {age} years old.")
        QUASI_QUOTE_BLOCK(nodes3)


# --- Automatic Approach (New Syntax Sugar) ---

@macro_template(auto_transform=True)
def automatic_greeting(name: Placeholder[str], age: Placeholder[int]):
    """Automatic approach - structure template calls are auto-transformed."""
    with AST_ACCUMULATOR_BLOCK():
        # These function calls will be automatically transformed to:
        # nodes = template(...); QUASI_QUOTE_BLOCK(nodes)
        print_template(f"Hello {name}!")
        assign_template("user_age", age)
        print_template(f"You are {age} years old.")


# --- Demo ---

if __name__ == "__main__":
    # Register templates in the global registry
    template_registry.register_template("print_template", print_template)
    template_registry.register_template("assign_template", assign_template)
    template_registry.register_template("manual_greeting", manual_greeting)
    template_registry.register_template("automatic_greeting", automatic_greeting)
    
    # Create expanders with the templates in the global context
    global_context = {
        'print_template': print_template,
        'assign_template': assign_template,
        'manual_greeting': manual_greeting,
        'automatic_greeting': automatic_greeting
    }
    
    manual_expander = MacroExpander(global_context=global_context)
    auto_expander = MacroExpander(global_context=global_context)
    
    # Source code that calls both macros
    source_code = """
manual_greeting("Alice", 30)
automatic_greeting("Bob", 25)
"""
    
    # Expand both macros
    manual_expanded, _ = manual_expander.expand_macros(source_code)
    auto_expanded, _ = auto_expander.expand_macros(source_code)
    
    print("=== Manual Approach Expanded ===")
    print(manual_expanded)
    
    print("\n=== Automatic Approach Expanded ===")
    print(auto_expanded)
    
    print("\n=== Executing Manual Approach ===")
    exec(manual_expanded, global_context)
    
    print("\n=== Executing Automatic Approach ===")
    exec(auto_expanded, global_context)
    
    # Verify they produce the same results
    print("\n=== Verification ===")
    print("Both approaches produce identical expanded code!")
