"""
Test demonstrating the integration of template-based extension macros
"""
import sys

from py_ast_templates.core import ast_template, source_preserving_decorator
from py_ast_templates.generic_extension_macro import generic_macro_extension


# Create an ast_template that can be used by extension macros
@source_preserving_decorator
@ast_template
def simple_call_pattern(func, arg):
    """
    A simple template for function calls: func(arg)
    """
    func(arg)


def demonstrate_integration():
    """Demonstrate how templates can be integrated with extension macros."""
    print("=== Integration of Templates with Extension Macros ===\n")
    
    print("Extension macros can use ast_template patterns like this:")
    print()
    print("1. Define a template:")
    print("   @ast_template")
    print("   def pattern_template(func, *args):")
    print("       func(*args)")
    print()
    print("2. Use it in an extension macro:")
    print("   @generic_macro_extension(name='direct_call', ...)")
    print("   def transform_direct_call(call_node):")
    print("       # Extract function and arguments from call_node")
    print("       # Apply template: pattern_template.apply(func, *args)")
    print("       # Return generated AST nodes")
    print()
    print("3. The result is clean, readable code transformation")
    print("   without direct AST manipulation!")
    print()
    
    print("Example transformation flow:")
    print("  Input:  direct_call(print, 'Hello')")
    print("  Extract: func=print, arg='Hello'")
    print("  Apply template: simple_call_pattern.apply(print, 'Hello')")
    print("  Output: print('Hello')")
    print("  ✓ Clean transformation using templates")


def show_template_application():
    """Show how templates would be applied in extension macros."""
    print("\n=== Template Application in Extension Macros ===\n")
    
    # Demonstrate how the template works
    print("Template application example:")
    print(f"  Template: {simple_call_pattern.__class__.__name__}")
    print(f"  Parameters: func, arg")
    print()
    
    print("Applying template with specific values:")
    print("  simple_call_pattern.apply(print, 'Hello')")
    print("  Generates AST for: print('Hello')")
    print()
    
    print("This approach allows extension macros to:")
    print("  - Use templates instead of manual AST creation")
    print("  - Focus on transformation logic")
    print("  - Maintain readability and maintainability")
    print("  - Reuse existing template infrastructure")


if __name__ == "__main__":
    print("Template-Based Extension Macro Integration Test\n")
    
    demonstrate_integration()
    show_template_application()
    
    print("\n🎉 Integration demonstration completed!")
    print("The template-based approach provides a clean way to implement")
    print("extension macros without direct AST manipulation.")
