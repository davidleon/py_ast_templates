"""
Comprehensive demo showing the perfect registry design.
This demonstrates how modules can have their own isolated macro environments.
"""
from py_ast_templates.registry import create_isolated_registry, registry_context, macro_template
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.core import Placeholder, source_preserving_decorator
from py_ast_templates.quoting import AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK
import ast


# Module A - Has its own set of macros
module_a_registry = create_isolated_registry("module_a")

with registry_context(module_a_registry):
    @macro_template
    def add_template(a: Placeholder[int], b: Placeholder[int]):
        with AST_ACCUMULATOR_BLOCK():
            result_ast = ast.Assign(
                targets=[ast.Name(id='sum_result', ctx=ast.Store())],
                value=ast.BinOp(
                    left=ast.Constant(value=a),
                    op=ast.Add(),
                    right=ast.Constant(value=b)
                )
            )
            QUASI_QUOTE_BLOCK(result_ast)


# Module B - Has its own set of macros (different from Module A)
module_b_registry = create_isolated_registry("module_b")

with registry_context(module_b_registry):
    @macro_template
    def multiply_template(x: Placeholder[int], y: Placeholder[int]):
        with AST_ACCUMULATOR_BLOCK():
            result_ast = ast.Assign(
                targets=[ast.Name(id='product_result', ctx=ast.Store())],
                value=ast.BinOp(
                    left=ast.Constant(value=x),
                    op=ast.Mult(),
                    right=ast.Constant(value=y)
                )
            )
            QUASI_QUOTE_BLOCK(result_ast)


def demonstrate_isolation():
    """Show that modules have isolated macro environments."""
    
    print("=== Module A Environment ===")
    with registry_context(module_a_registry):
        expander = MacroExpander()
        code, _ = expander.expand_macros("add_template(3, 4)")
        print("Expanded code:", code)
        # This should work because add_template is in module_a's registry
    
    print("\n=== Module B Environment ===")
    with registry_context(module_b_registry):
        expander = MacroExpander()
        code, _ = expander.expand_macros("multiply_template(3, 4)")
        print("Expanded code:", code)
        # This should work because multiply_template is in module_b's registry
    
    print("\n=== Cross-module isolation ===")
    # Try to use module A's macro in module B's context (should fail)
    with registry_context(module_b_registry):
        expander = MacroExpander()
        try:
            code, _ = expander.expand_macros("add_template(3, 4)")
            print("ERROR: Should not have been able to expand add_template in module B context!")
        except ValueError as e:
            print("Correctly failed to find add_template in module B:", str(e))
    
    # Try to use module B's macro in module A's context (should fail)
    with registry_context(module_a_registry):
        expander = MacroExpander()
        try:
            code, _ = expander.expand_macros("multiply_template(3, 4)")
            print("ERROR: Should not have been able to expand multiply_template in module A context!")
        except ValueError as e:
            print("Correctly failed to find multiply_template in module A:", str(e))


def demonstrate_explicit_registry_usage():
    """Show how to explicitly specify which registry to use."""
    
    print("\n=== Explicit Registry Usage ===")
    
    # Create expander with module A's registry explicitly
    expander_a = MacroExpander(macro_registry=module_a_registry)
    code_a, _ = expander_a.expand_macros("add_template(5, 6)")
    print("Module A expander result:", code_a)
    
    # Create expander with module B's registry explicitly
    expander_b = MacroExpander(macro_registry=module_b_registry)
    code_b, _ = expander_b.expand_macros("multiply_template(5, 6)")
    print("Module B expander result:", code_b)


def demonstrate_fallback_to_global():
    """Show how the system falls back to global registry when no context is set."""
    
    print("\n=== Fallback to Global Registry ===")
    
    # Outside any context, should fall back to global registry
    expander = MacroExpander()
    # This would use macros registered in the global registry
    
    print("When no context is set, MacroExpander uses the global registry by default.")


if __name__ == "__main__":
    demonstrate_isolation()
    demonstrate_explicit_registry_usage()
    demonstrate_fallback_to_global()
    print("\n=== All demonstrations completed successfully! ===")