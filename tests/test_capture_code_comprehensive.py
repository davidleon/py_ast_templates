"""
Tests for the capture_code module to improve coverage.
"""
import ast
import pytest
from py_ast_templates.capture_code import CAPTURE_CODE, capture_code_block


def test_capture_code_context_manager():
    """Test CAPTURE_CODE context manager basic functionality."""
    capture_code = CAPTURE_CODE()
    
    assert hasattr(capture_code, 'captured_ast')
    assert isinstance(capture_code.captured_ast, list)
    assert len(capture_code.captured_ast) == 0
    
    # Test __enter__ and __exit__
    captured_ast = capture_code.__enter__()
    assert captured_ast is capture_code.captured_ast
    
    # Add an item to the captured AST
    capture_code.captured_ast.append("test_item")
    assert len(capture_code.captured_ast) == 1
    assert capture_code.captured_ast[0] == "test_item"
    
    # Test __exit__
    result = capture_code.__exit__(None, None, None)
    # __exit__ should return None


def test_capture_code_with_exception_handling():
    """Test CAPTURE_CODE __exit__ method with exceptions."""
    capture_code = CAPTURE_CODE()
    
    # Test normal exit
    result = capture_code.__exit__(None, None, None)
    assert result is None
    
    # Test exit with exception
    exc_type = ValueError
    exc_val = ValueError("test error")
    exc_tb = None
    
    result = capture_code.__exit__(exc_type, exc_val, exc_tb)
    assert result is None


def test_capture_code_block_decorator():
    """Test capture_code_block decorator function."""
    
    @capture_code_block
    def test_function():
        x = 10
        y = x + 5
        return y
    
    # Should return the body of the function as AST nodes
    assert isinstance(test_function, list)
    assert len(test_function) > 0
    # Each item should be an AST node
    for node in test_function:
        assert isinstance(node, ast.AST)


def test_capture_code_block_decorator_with_async_function():
    """Test capture_code_block decorator with async function."""
    
    @capture_code_block
    async def async_test_function():
        x = 10
        y = x + 5
        return y
    
    # Should return the body of the function as AST nodes
    assert isinstance(async_test_function, list)
    assert len(async_test_function) > 0
    # Each item should be an AST node
    for node in async_test_function:
        assert isinstance(node, ast.AST)


def test_capture_code_independent_usage():
    """Test CAPTURE_CODE independent usage pattern."""
    capture_code = CAPTURE_CODE()
    
    with capture_code as captured_ast:
        assert captured_ast is capture_code.captured_ast
        assert isinstance(captured_ast, list)
        assert len(captured_ast) == 0
    
    # After context, captured_ast should still be accessible
    assert hasattr(capture_code, 'captured_ast')


def test_capture_code_with_control_flow():
    """Test CAPTURE_CODE with control flow statements."""
    
    @capture_code_block
    def control_flow_function():
        if True:
            x = 10
        else:
            y = 20
        
        for i in range(5):
            print(i)
    
    # Should return the body with control flow statements
    assert isinstance(control_flow_function, list)
    assert len(control_flow_function) == 2  # if statement and for loop
    
    # First should be If statement
    assert isinstance(control_flow_function[0], ast.If)
    # Second should be For statement
    assert isinstance(control_flow_function[1], ast.For)


def test_capture_code_with_loop():
    """Test CAPTURE_CODE with loop statements."""
    
    @capture_code_block
    def loop_function():
        for i in range(10):
            if i % 2 == 0:
                print(i)
    
    # Should return the for loop statement
    assert isinstance(loop_function, list)
    assert len(loop_function) == 1
    assert isinstance(loop_function[0], ast.For)


def test_capture_code_with_try_except():
    """Test CAPTURE_CODE with try/except statements."""
    
    @capture_code_block
    def try_except_function():
        try:
            x = 1 / 0
        except ZeroDivisionError:
            print("Error occurred")
    
    # Should return the try/except statement
    assert isinstance(try_except_function, list)
    assert len(try_except_function) == 1
    assert isinstance(try_except_function[0], ast.Try)


if __name__ == "__main__":
    test_capture_code_context_manager()
    test_capture_code_with_exception_handling()
    test_capture_code_block_decorator()
    test_capture_code_block_decorator_with_async_function()
    test_capture_code_independent_usage()
    test_capture_code_with_control_flow()
    test_capture_code_with_loop()
    test_capture_code_with_try_except()
    print("All capture_code tests passed!")