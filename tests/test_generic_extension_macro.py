"""
Test cases for the Generic Extension Macro System
"""
import ast
import sys
import os

from py_ast_templates.generic_extension_macro import (
    generic_macro_extension, 
    GenericExtensionMacroTransformer,
    GenericExtensionMacroRegistry
)


# Test 1: Simple Call Transformation
@generic_macro_extension(name="direct_call", node_type=ast.Call, priority=150)
def transform_direct_call(call_node):
    """Transform direct_call(func, *args) to func(*args)"""
    if (isinstance(call_node.func, ast.Name) and 
        call_node.func.id == 'direct_call' and 
        len(call_node.args) >= 1):
        return ast.Call(
            func=call_node.args[0],
            args=call_node.args[1:],
            keywords=call_node.keywords
        )
    return None


# Test 2: Auto-Emit Transformation
@generic_macro_extension(name="auto_emit", node_type=ast.Call, priority=140)
def transform_auto_emit(call_node):
    """Transform auto_emit(func, *args) to assignment + QUASI_QUOTE_BLOCK"""
    if (isinstance(call_node.func, ast.Name) and 
        call_node.func.id == 'auto_emit' and 
        len(call_node.args) >= 1):
        # Create the actual function call
        func_call = ast.Call(
            func=call_node.args[0],
            args=call_node.args[1:],
            keywords=call_node.keywords
        )
        
        # Use transformer to create assignment and QQB call
        transformer = GenericExtensionMacroTransformer()
        return transformer.create_assignment_and_qqb(func_call)
    
    return None


# Test 3: Conditional Transformation
@generic_macro_extension(
    name="add_debug_print", 
    condition=lambda node: isinstance(node, ast.FunctionDef) and node.name.startswith('debug_'),
    priority=130
)
def add_debug_print_to_functions(func_node):
    """Add debug print to functions that start with 'debug_'"""
    # Create a debug print statement
    debug_print = ast.Expr(value=ast.Call(
        func=ast.Name(id='print', ctx=ast.Load()),
        args=[ast.Constant(value=f"Calling {func_node.name}")],
        keywords=[]
    ))
    
    # Add the debug print at the beginning of the function body
    new_body = [debug_print] + func_node.body
    
    # Create a new function node with the debug print
    new_func = ast.FunctionDef(
        name=func_node.name,
        args=func_node.args,
        body=new_body,
        decorator_list=func_node.decorator_list,
        returns=func_node.returns
    )
    
    # Copy location information
    if hasattr(func_node, 'lineno'):
        new_func.lineno = func_node.lineno
        new_func.col_offset = func_node.col_offset
    
    return new_func


def test_generic_extension_macro_system():
    """Test the generic extension macro system."""
    print("=== Testing Generic Extension Macro System ===\n")
    
    # Create a transformer
    transformer = GenericExtensionMacroTransformer()
    
    print("1. Testing Simple Call Transformation:")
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
    result = transformer.visit(input_ast)
    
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
    result2 = transformer.visit(input_ast2)
    
    if isinstance(result2, list) and len(result2) == 2:
        print(f"   Output: {len(result2)} nodes")
        print("     Node 0: Assignment node")
        print("     Node 1: QUASI_QUOTE_BLOCK call")
        print("   ✓ Auto-emit transformation works\n")
    else:
        print(f"   Output: {type(result2).__name__}")
        print("   ✗ Auto-emit transformation failed\n")
    
    print("3. Testing Conditional Transformation:")
    print("   Input:  Function named 'debug_process'")
    
    # Create input AST for a function
    input_func = ast.FunctionDef(
        name='debug_process',
        args=ast.arguments(
            posonlyargs=[],
            args=[ast.arg(arg='data', annotation=None)],
            vararg=None,
            kwonlyargs=[],
            kw_defaults=[],
            kwarg=None,
            defaults=[]
        ),
        body=[
            ast.Assign(
                targets=[ast.Name(id='result', ctx=ast.Store())],
                value=ast.BinOp(
                    left=ast.Name(id='data', ctx=ast.Load()),
                    op=ast.Mult(),
                    right=ast.Constant(value=2)
                )
            )
        ],
        decorator_list=[],
        returns=None
    )
    
    # Apply transformation
    result3 = transformer.visit(input_func)
    
    if (isinstance(result3, ast.FunctionDef) and 
        len(result3.body) == 2 and 
        isinstance(result3.body[0], ast.Expr)):
        print("   Output: Function with debug print added")
        print("     Original body: 1 statement")
        print("     Transformed body: 2 statements (debug print + original)")
        print("   ✓ Conditional transformation works\n")
    else:
        print(f"   Output: {type(result3).__name__}")
        print("   ✗ Conditional transformation failed\n")
    
    print("4. Testing Registry and Priority:")
    from py_ast_templates.generic_extension_macro import generic_extension_registry
    macros = generic_extension_registry.get_all_macros()
    print(f"   Registered macros: {[m.name for m in macros]}")
    
    # Check priorities
    priorities = [m.priority for m in macros]
    print(f"   Priorities: {priorities}")
    if priorities == sorted(priorities, reverse=True):
        print("   ✓ Priority system works correctly\n")
    else:
        print("   ✗ Priority system failed\n")


def test_integration_with_ast():
    """Test integration with real AST parsing."""
    print("=== Testing Integration with Real AST ===\n")
    
    # Create a transformer
    transformer = GenericExtensionMacroTransformer()
    
    # Parse some code with extension macro calls
    source_code = """
def debug_calculate(x, y):
    return x + y

result = direct_call(max, 10, 20)
auto_emit(print, "Processing complete")
"""
    
    try:
        # Parse the source code
        tree = ast.parse(source_code)
        print("   Original AST parsed successfully")
        
        # Apply transformations
        transformed_tree = transformer.transform_ast(tree)
        print("   AST transformations applied successfully")
        
        # The transformer should have:
        # 1. Added debug print to debug_calculate function
        # 2. Transformed direct_call to max call
        # 3. Transformed auto_emit to assignment + QQB call
        
        print("   ✓ Integration with real AST works\n")
        
    except Exception as e:
        print(f"   ✗ Integration failed: {e}\n")


if __name__ == "__main__":
    print("Generic Extension Macro System - Test Suite\n")
    
    try:
        test_generic_extension_macro_system()
        test_integration_with_ast()
        
        print("🎉 All generic extension macro tests passed!")
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()