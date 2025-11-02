import ast
import pytest
from py_ast_templates.capture_code import CAPTURE_CODE, capture_code_block


def test_capture_code_context_manager():
    """Test CAPTURE_CODE context manager basic functionality."""
    # Test __init__ method
    capture_code = CAPTURE_CODE()
    assert hasattr(capture_code, 'captured_ast')
    assert isinstance(capture_code.captured_ast, list)
    assert len(capture_code.captured_ast) == 0

    # Test __enter__ method
    captured_ast = capture_code.__enter__()
    assert captured_ast is capture_code.captured_ast
    assert isinstance(captured_ast, list)

    # Test that we can append to the captured_ast list
    captured_ast.append("test_item")
    assert len(capture_code.captured_ast) == 1
    assert capture_code.captured_ast[0] == "test_item"


def test_capture_code_with_exception_handling():
    """Test CAPTURE_CODE __exit__ method with exceptions."""
    capture_code = CAPTURE_CODE()
    
    # Test __exit__ method with no exception
    result = capture_code.__exit__(None, None, None)
    assert result is None  # __exit__ should return None for normal exit
    
    # Test __exit__ method with exception
    try:
        raise ValueError("Test exception")
    except ValueError as e:
        exc_type = type(e)
        exc_val = e
        exc_tb = e.__traceback__
        result = capture_code.__exit__(exc_type, exc_val, exc_tb)
        assert result is None  # __exit__ should return None


def test_capture_code_block_decorator():
    """Test capture_code_block decorator function."""
    
    # Test normal usage
    @capture_code_block
    def sample_function():
        x = 10
        y = x + 5
        return y
    
    # The decorator should return a list of AST nodes
    assert isinstance(sample_function, list)
    assert len(sample_function) > 0
    assert all(isinstance(node, ast.AST) for node in sample_function)
    
    # Check that we have the expected statements
    assert len(sample_function) == 3  # x = 10, y = x + 5, return y
    assert isinstance(sample_function[0], ast.Assign)
    assert isinstance(sample_function[1], ast.Assign)
    assert isinstance(sample_function[2], ast.Return)


def test_capture_code_block_decorator_with_async_function():
    """Test capture_code_block decorator with async function."""
    
    # Test with async function
    @capture_code_block
    async def async_sample_function():
        x = 10
        y = x + 5
        return y
    
    # The decorator should return a list of AST nodes
    assert isinstance(async_sample_function, list)
    assert len(async_sample_function) > 0
    assert all(isinstance(node, ast.AST) for node in async_sample_function)
    
    # Check that we have the expected statements
    assert len(async_sample_function) == 3  # x = 10, y = x + 5, return y
    assert isinstance(async_sample_function[0], ast.Assign)
    assert isinstance(async_sample_function[1], ast.Assign)
    assert isinstance(async_sample_function[2], ast.Return)


def test_capture_code_independent_usage():
    """Test CAPTURE_CODE independent usage pattern."""
    capture_code = CAPTURE_CODE()
    
    # Test the context manager usage
    with capture_code as captured_ast:
        # This is where code would normally be captured
        # but in this test we're just verifying the context manager works
        assert isinstance(captured_ast, list)
        assert captured_ast is capture_code.captured_ast
    
    # After the context, the captured_ast should still be accessible
    assert hasattr(capture_code, 'captured_ast')


def test_capture_code_with_control_flow():
    """Test CAPTURE_CODE with control flow statements."""
    
    @capture_code_block
    def function_with_if():
        if True:
            x = 10
        else:
            x = 20
        return x
    
    assert isinstance(function_with_if, list)
    assert len(function_with_if) == 2  # if statement and return statement
    assert isinstance(function_with_if[0], ast.If)
    assert isinstance(function_with_if[1], ast.Return)


def test_capture_code_with_loop():
    """Test CAPTURE_CODE with loop statements."""
    
    @capture_code_block
    def function_with_loop():
        for i in range(5):
            print(i)
        return "done"
    
    assert isinstance(function_with_loop, list)
    assert len(function_with_loop) == 2  # for loop and return statement
    assert isinstance(function_with_loop[0], ast.For)
    assert isinstance(function_with_loop[1], ast.Return)


def test_capture_code_with_try_except():
    """Test CAPTURE_CODE with try/except statements."""
    
    @capture_code_block
    def function_with_try_except():
        try:
            x = 10
        except ValueError:
            x = 0
        return x
    
    assert isinstance(function_with_try_except, list)
    assert len(function_with_try_except) == 2  # try/except block and return statement
    assert isinstance(function_with_try_except[0], ast.Try)
    assert isinstance(function_with_try_except[1], ast.Return)


if __name__ == "__main__":
    test_capture_code_context_manager()
    test_capture_code_with_exception_handling()
    test_capture_code_block_decorator()
    test_capture_code_block_decorator_with_async_function()
    test_capture_code_independent_usage()
    test_capture_code_with_control_flow()
    test_capture_code_with_loop()
    test_capture_code_with_try_except()
    print("All additional capture_code tests passed!")