import ast
import pytest
from py_ast_templates.compiler import compile_ast, exec_ast

def test_compile_ast():
    """Test that compile_ast correctly compiles an AST module."""
    # Create a simple AST module
    module_ast = ast.parse("x = 1 + 2")
    
    # Compile the AST
    code = compile_ast(module_ast)
    
    # Verify that we get a CodeType object
    assert isinstance(code, type(compile("", "", "exec")))
    
    # Verify that the code can be executed
    globals_dict = {}
    locals_dict = {}
    exec(code, globals_dict, locals_dict)
    
    # Verify that the compiled code works correctly
    assert 'x' in locals_dict
    assert locals_dict['x'] == 3

def test_compile_ast_with_filename():
    """Test that compile_ast works with a custom filename."""
    # Create a simple AST module
    module_ast = ast.parse("y = 5 * 3")
    
    # Compile the AST with a custom filename
    code = compile_ast(module_ast, filename="<test_code>")
    
    # Verify that we get a CodeType object
    assert isinstance(code, type(compile("", "", "exec")))
    
    # Verify that the code can be executed
    globals_dict = {}
    locals_dict = {}
    exec(code, globals_dict, locals_dict)
    
    # Verify that the compiled code works correctly
    assert 'y' in locals_dict
    assert locals_dict['y'] == 15

def test_exec_ast():
    """Test that exec_ast correctly executes compiled code."""
    # Create and compile a simple AST module
    module_ast = ast.parse("z = 10 - 4")
    code = compile_ast(module_ast)
    
    # Execute the code using exec_ast
    globals_dict = {}
    locals_dict = {}
    exec_ast(code, globals_dict, locals_dict)
    
    # Verify that the code was executed correctly
    assert 'z' in locals_dict
    assert locals_dict['z'] == 6

def test_exec_ast_with_exception():
    """Test that exec_ast properly propagates exceptions."""
    # Create and compile an AST module that will raise an exception
    module_ast = ast.parse("1 / 0")
    code = compile_ast(module_ast)
    
    # Execute the code using exec_ast and expect an exception
    globals_dict = {}
    locals_dict = {}
    
    with pytest.raises(ZeroDivisionError):
        exec_ast(code, globals_dict, locals_dict)

def test_exec_ast_with_existing_globals():
    """Test that exec_ast works with existing global variables."""
    # Create and compile an AST module that uses a global variable
    module_ast = ast.parse("result = global_var * 2")
    code = compile_ast(module_ast)
    
    # Execute the code using exec_ast with a global variable
    globals_dict = {'global_var': 7}
    locals_dict = {}
    exec_ast(code, globals_dict, locals_dict)
    
    # Verify that the code was executed correctly
    assert 'result' in locals_dict
    assert locals_dict['result'] == 14