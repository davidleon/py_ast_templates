"""
Enhanced CAPTURE_CODE functionality that works in structure templates.
"""
import ast
import inspect
import textwrap
import sys # Import sys
from typing import List, Any, Optional


class CAPTURE_CODE:
    """
    Context manager that marks a block of Python code to be captured as AST nodes
    by the MacroExpander. The captured AST nodes are then automatically added
    to the current AST accumulator.
    """
    def __init__(self, auto_capture: bool = False):
        self.auto_capture = auto_capture
        self.captured_ast = []  # List to store captured AST nodes
        self._captured_nodes = None # To store captured nodes by MacroExpander
        self._caller_frame = None # To store caller frame for MacroExpander

    def __enter__(self):
        # Store the caller frame information for the MacroExpander to use
        self._caller_frame = sys._getframe(1)
        return self.captured_ast # Return captured_ast for 'with ... as' syntax

    def __exit__(self, exc_type, exc_val, exc_tb):
        # The actual AST capture and appending to accumulator is handled by MacroExpander
        return None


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