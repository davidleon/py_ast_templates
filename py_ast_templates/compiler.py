import ast
import sys
import types
from typing import Any
from ast import unparse

def compile_ast(module_ast: ast.Module, filename: str = "<macro_generated_code>") -> types.CodeType:
    """Compiles a transformed AST into executable code."""
    # Ensure all AST nodes have line numbers for proper traceback
    ast.fix_missing_locations(module_ast)
    return compile(module_ast, filename, 'exec')

def exec_ast(code: types.CodeType, globals_dict: dict[str, Any], locals_dict: dict[str, Any]):
    """Execute compiled AST code."""
    try:
        exec(code, globals_dict, locals_dict)
    except Exception:
        # Re-raise the exception so the custom exception hook can handle it
        raise