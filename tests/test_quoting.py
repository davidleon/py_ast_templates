"""
Tests for the quoting module to improve coverage.
"""
import ast
import pytest
from py_ast_templates.quoting import (
    AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK, quasi_quote_literal,
    _evaluate_ast_node, _handle_function_call_arg, _handle_list_arg,
    _handle_name_arg, _handle_ast_node_arg
)
from py_ast_templates.hygiene import gensym


def test_ast_accumulator_block_basic():
    """Test basic AST_ACCUMULATOR_BLOCK functionality."""
    accumulator = AST_ACCUMULATOR_BLOCK()
    
    # Test __enter__ and __exit__
    with accumulator as acc:
        assert isinstance(acc, list)
        assert len(acc) == 0
        acc.append("test_item")
    
    assert len(accumulator.accumulator) == 1
    assert accumulator.accumulator[0] == "test_item"


def test_ast_accumulator_block_with_custom_accumulator():
    """Test AST_ACCUMULATOR_BLOCK with custom accumulator."""
    custom_acc = ["existing_item"]
    accumulator = AST_ACCUMULATOR_BLOCK(custom_acc)
    
    with accumulator as acc:
        assert acc is custom_acc
        acc.append("new_item")
    
    assert len(custom_acc) == 2
    assert custom_acc[0] == "existing_item"
    assert custom_acc[1] == "new_item"


def test_evaluate_ast_node_constant():
    """Test _evaluate_ast_node with constant values."""
    const_node = ast.Constant(value=42)
    exec_globals = {}
    
    result = _evaluate_ast_node(const_node, exec_globals)
    assert result == 42


def test_evaluate_ast_node_name():
    """Test _evaluate_ast_node with name references."""
    name_node = ast.Name(id='test_var', ctx=ast.Load())
    exec_globals = {'test_var': 'test_value'}
    
    result = _evaluate_ast_node(name_node, exec_globals)
    assert result == 'test_value'


def test_evaluate_ast_node_list():
    """Test _evaluate_ast_node with list nodes."""
    list_node = ast.List(
        elts=[ast.Constant(value=1), ast.Constant(value=2)],
        ctx=ast.Load()
    )
    exec_globals = {}
    
    result = _evaluate_ast_node(list_node, exec_globals)
    assert result == [1, 2]


def test_evaluate_ast_node_call_gensym():
    """Test _evaluate_ast_node with gensym calls."""
    call_node = ast.Call(
        func=ast.Name(id='gensym', ctx=ast.Load()),
        args=[ast.Constant(value='test')],
        keywords=[]
    )
    exec_globals = {'gensym': gensym}
    
    result = _evaluate_ast_node(call_node, exec_globals)
    assert isinstance(result, object)  # gensym returns a UniqueName object
    assert hasattr(result, 'id')


def test_handle_function_call_arg():
    """Test _handle_function_call_arg functionality."""
    accumulator = []
    call_node = ast.Call(
        func=ast.Name(id='test_func', ctx=ast.Load()),
        args=[],
        keywords=[]
    )
    
    _handle_function_call_arg(call_node, accumulator)
    
    assert len(accumulator) == 1
    assert accumulator[0] is call_node


def test_handle_list_arg_ast_list():
    """Test _handle_list_arg with AST List node."""
    accumulator = []
    list_node = ast.List(
        elts=[ast.Constant(value=1), ast.Constant(value=2)],
        ctx=ast.Load()
    )
    
    _handle_list_arg(list_node, accumulator)
    
    assert len(accumulator) == 2
    assert isinstance(accumulator[0], ast.Constant)
    assert isinstance(accumulator[1], ast.Constant)


def test_handle_list_arg_python_list():
    """Test _handle_list_arg with Python list."""
    accumulator = []
    python_list = [ast.Constant(value=1), ast.Constant(value=2)]
    
    _handle_list_arg(python_list, accumulator)
    
    assert len(accumulator) == 2
    assert isinstance(accumulator[0], ast.Constant)
    assert isinstance(accumulator[1], ast.Constant)


def test_handle_name_arg():
    """Test _handle_name_arg functionality."""
    accumulator = []
    name_node = ast.Name(id='test_var', ctx=ast.Load())
    
    _handle_name_arg(name_node, accumulator)
    
    assert len(accumulator) == 1
    assert accumulator[0] is name_node


def test_handle_ast_node_arg():
    """Test _handle_ast_node_arg functionality."""
    accumulator = []
    node = ast.Constant(value=42)
    
    _handle_ast_node_arg(node, accumulator)
    
    assert len(accumulator) == 1
    assert accumulator[0] is node


def test_quasi_quote_literal_context_manager():
    """Test quasi_quote_literal context manager."""
    qql = quasi_quote_literal()
    
    # Test __enter__ and __exit__
    with qql as context:
        assert context is qql


def test_quasi_quote_block_basic():
    """Test QUASI_QUOTE_BLOCK basic functionality."""
    accumulator = []
    exec_globals = {}
    
    # Test with a simple AST node
    node = ast.Constant(value=42)
    QUASI_QUOTE_BLOCK(node, accumulator, exec_globals)
    
    assert len(accumulator) == 1
    assert accumulator[0] is node


def test_quasi_quote_block_with_list():
    """Test QUASI_QUOTE_BLOCK with list of nodes."""
    accumulator = []
    exec_globals = {}
    
    # Test with a list of AST nodes
    nodes = [ast.Constant(value=1), ast.Constant(value=2)]
    QUASI_QUOTE_BLOCK(nodes, accumulator, exec_globals)
    
    assert len(accumulator) == 2
    assert isinstance(accumulator[0], ast.Constant)
    assert isinstance(accumulator[1], ast.Constant)


if __name__ == "__main__":
    test_ast_accumulator_block_basic()
    test_ast_accumulator_block_with_custom_accumulator()
    test_evaluate_ast_node_constant()
    test_evaluate_ast_node_name()
    test_evaluate_ast_node_list()
    test_evaluate_ast_node_call_gensym()
    test_handle_function_call_arg()
    test_handle_list_arg_ast_list()
    test_handle_list_arg_python_list()
    test_handle_name_arg()
    test_handle_ast_node_arg()
    test_quasi_quote_literal_context_manager()
    test_quasi_quote_block_basic()
    test_quasi_quote_block_with_list()
    print("All quoting tests passed!")