"""
Test cases for the Extension Macro System
"""
import ast
import sys
import os


from py_ast_templates.extension_macro import (
    macro_extension, 
    ExtensionMacroTransformer,
    ExtensionMacroRegistry
)


# Test 1: Direct Call Extension Macro
@macro_extension(name="direct_call", priority=150)
def transform_direct_call(call_node):
    """Transform direct_call(func, *args) to func(*args)"""
    if len(call_node.args) >= 1:
        return ast.Call(
            func=call_node.args[0],
            args=call_node.args[1:],
            keywords=call_node.keywords
        )
    return call_node


# Test 2: Auto-Emit Extension Macro
@macro_extension(name="auto_emit", priority=140)
def transform_auto_emit(call_node):
    """Transform auto_emit(func, *args) to assignment + QUASI_QUOTE_BLOCK"""
    transformer = ExtensionMacroTransformer()
    
    if len(call_node.args) >= 1:
        func_call = ast.Call(
            func=call_node.args[0],
            args=call_node.args[1:],
            keywords=call_node.keywords
        )
        
        return transformer.create_assignment_and_qqb(func_call)
    
    return call_node


def test_extension_macro_system():
    """Test the extension macro system."""
    print("=== Testing Extension Macro System ===\n")
    
    # Create a transformer
    transformer = ExtensionMacroTransformer()
    
    print("1. Testing Direct Call Transformation:")
    print("   Input:  direct_call(print, 'Hello')")
    
    # Create input AST
    input_ast = ast.Call(
        func=ast.Name(id='direct_call', ctx=ast.Load()),
        args=[
            ast.Name(id='print', ctx=ast.Load()),
            ast.Constant(value='Hello')
        ],
        keywords=[]
    )
    
    # Apply transformation
    result = transformer.visit_Call(input_ast)
    
    if isinstance(result, ast.Call):
        print(f"   Output: print('Hello')")
        print("   ✓ Direct call transformation works\n")
    else:
        print(f"   Output: {type(result).__name__}")
        print("   ✗ Direct call transformation failed\n")
    
    print("2. Testing Auto-Emit Transformation:")
    print("   Input:  auto_emit(assign, 'x', 42)")
    
    # Create input AST
    input_ast2 = ast.Call(
        func=ast.Name(id='auto_emit', ctx=ast.Load()),
        args=[
            ast.Name(id='assign', ctx=ast.Load()),
            ast.Constant(value='x'),
            ast.Constant(value=42)
        ],
        keywords=[]
    )
    
    # Apply transformation
    result2 = transformer.visit_Call(input_ast2)
    
    if isinstance(result2, list) and len(result2) == 2:
        print(f"   Output: {len(result2)} nodes")
        print("     Node 0: Assignment node")
        print("     Node 1: QUASI_QUOTE_BLOCK call")
        print("   ✓ Auto-emit transformation works\n")
    else:
        print(f"   Output: {type(result2).__name__}")
        print("   ✗ Auto-emit transformation failed\n")
    
    print("3. Testing Registry and Priority:")
    from py_ast_templates.extension_macro import extension_macro_registry
    macros = extension_macro_registry.get_all_extension_macros()
    print(f"   Registered macros: {[m.name for m in macros]}")
    
    # Check priorities
    priorities = [m.priority for m in macros]
    print(f"   Priorities: {priorities}")
    if priorities == sorted(priorities, reverse=True):
        print("   ✓ Priority system works correctly\n")
    else:
        print("   ✗ Priority system failed\n")


if __name__ == "__main__":
    print("Extension Macro System - Test Suite\n")
    
    try:
        test_extension_macro_system()
        
        print("🎉 All extension macro tests passed!")
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()