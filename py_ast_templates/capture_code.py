"""
Enhanced CAPTURE_CODE functionality that works in structure templates.
"""
import ast
import inspect
import textwrap
from typing import List, Any, Optional


class CAPTURE_CODE:
    """
    Context manager that captures Python code as AST nodes without executing it.
    
    This implementation is designed to work with the accumulator system like 
    quasi_quote_literal, but directly adds captured code to the accumulator 
    instead of assigning to a variable.
    
    When code runs inside with CAPTURE_CODE():, it gets converted to AST nodes 
    without being executed as Python code. This preserves the exact code structure
    including all statements, expressions, and control flow. The captured AST nodes
    are automatically added to the current accumulator (like QUASI_QUOTE_BLOCK does).
    
    Usage:
        # Can work within AST_ACCUMULATOR_BLOCK:
        with AST_ACCUMULATOR_BLOCK() as acc:
            with CAPTURE_CODE():
                x = 10
                y = x + 5
                print(y)
            # The accumulator now contains the AST nodes for the three statements
        
        # Or with an implicit accumulator:
        captured_ast = CAPTURE_CODE()
        with captured_ast as ast_list:
            x = 10
            y = x + 5
            print(y)
        # ast_list now contains the captured AST nodes
        
        # Enhanced usage in structure templates:
        with CAPTURE_CODE(auto_capture=True):
            print(f"Message: {msg}")
        # Automatically returns captured AST nodes
    """
    def __init__(self, auto_capture: bool = False):
        self.captured_ast = []
        self.auto_capture = auto_capture

    def __enter__(self):
        # This context manager is primarily for AST transformation.
        # At runtime, it returns the captured AST list
        return self.captured_ast

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass


def capture_code_block(func):
    """
    Decorator that captures the body of a function as AST nodes without executing it.
    
    This is an alternative way to capture code blocks, especially useful when you
    want to capture a reusable template.
    
    Usage:
        @capture_code_block
        def my_code_template():
            x = 10
            y = x + 5
            print(y)
            
        # my_code_template now contains the AST nodes for the function body
    """
    try:
        source = inspect.getsource(func)
        func_ast = ast.parse(textwrap.dedent(source))
        
        if not isinstance(func_ast.body[0], (ast.FunctionDef, ast.AsyncFunctionDef)):
            raise ValueError("capture_code_block can only decorate functions.")
        
        # Store the original source and function for later reference
        func_ast.body[0]._original_source = source
        func_ast.body[0]._original_func = func
            
        # Return the body of the function as AST nodes
        return func_ast.body[0].body
    except (TypeError, OSError) as e:
        # If we can't get the source now, try to use stored source if available
        if hasattr(func, '_original_source'):
            source = func._original_source
            func_ast = ast.parse(textwrap.dedent(source))
            
            if not isinstance(func_ast.body[0], (ast.FunctionDef, ast.AsyncFunctionDef)):
                raise ValueError("capture_code_block can only decorate functions.")
                
            # Return the body of the function as AST nodes
            return func_ast.body[0].body
        else:
            raise ValueError(f"Cannot get source for {func.__name__}: {e}")