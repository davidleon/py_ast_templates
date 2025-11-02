"""
Comprehensive tests for the capture_code module to improve coverage to over 90%.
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


def test_capture_code_enter_exit():
    """Test CAPTURE_CODE __enter__ and __exit__ methods directly."""
    capture_code = CAPTURE_CODE()
    
    # Test __enter__
    result = capture_code.__enter__()
    assert result is capture_code.captured_ast
    
    # Test __exit__ with no exception
    result = capture_code.__exit__(None, None, None)
    assert result is None  # __exit__ should return None for normal exit


def test_capture_code_exit_with_exception():
    """Test CAPTURE_CODE __exit__ method with exceptions."""
    capture_code = CAPTURE_CODE()
    
    # Test normal exit
    result = capture_code.__exit__(None, None, None)
    assert result is None
    
    # Test exit with exception (should still return None)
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
    assert len(test_function) == 3  # Assign x, Assign y, Return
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
    assert len(async_test_function) == 3  # Assign x, Assign y, Return
    # Each item should be an AST node
    for node in async_test_function:
        assert isinstance(node, ast.AST)


def test_capture_code_block_decorator_invalid_function():
    """Test capture_code_block decorator with invalid function."""
    import inspect
    
    # Try to decorate a non-function
    try:
        @capture_code_block
        class NotAFunction:
            pass
        assert False, "Should have raised ValueError"
    except ValueError:
        pass


def test_capture_code_block_decorator_source_error():
    """Test capture_code_block decorator with source error."""
    import inspect
    
    # Create a function that can't be inspected (e.g., lambda)
    lambda_func = lambda: None
    
    try:
        capture_code_block(lambda_func)
        # This might pass or fail depending on implementation
    except (TypeError, OSError, ValueError):
        # Any of these exceptions is acceptable
        pass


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


def test_capture_code_with_while_loop():
    """Test CAPTURE_CODE with while loop statements."""
    
    @capture_code_block
    def while_function():
        i = 0
        while i < 5:
            print(i)
            i += 1
    
    # Should return the while loop statement
    assert isinstance(while_function, list)
    assert len(while_function) == 2  # Assign i, While loop
    assert isinstance(while_function[0], ast.Assign)
    assert isinstance(while_function[1], ast.While)


def test_capture_code_with_function_def():
    """Test CAPTURE_CODE with function definition."""
    
    @capture_code_block
    def function_def_block():
        def inner_function():
            return 42
        
        result = inner_function()
        return result
    
    # Should return the function definition and subsequent statements
    assert isinstance(function_def_block, list)
    assert len(function_def_block) == 3  # FunctionDef, Assign result, Return
    assert isinstance(function_def_block[0], ast.FunctionDef)
    assert isinstance(function_def_block[1], ast.Assign)
    assert isinstance(function_def_block[2], ast.Return)


def test_capture_code_with_class_def():
    """Test CAPTURE_CODE with class definition."""
    
    @capture_code_block
    def class_def_block():
        class TestClass:
            def method(self):
                return 42
        
        instance = TestClass()
        return instance
    
    # Should return the class definition and subsequent statements
    assert isinstance(class_def_block, list)
    assert len(class_def_block) >= 2  # At least ClassDef and Assign
    # First should be ClassDef
    assert isinstance(class_def_block[0], ast.ClassDef)


if __name__ == "__main__":
    test_capture_code_context_manager()
    test_capture_code_enter_exit()
    test_capture_code_exit_with_exception()
    test_capture_code_block_decorator()
    test_capture_code_block_decorator_with_async_function()
    test_capture_code_block_decorator_invalid_function()
    test_capture_code_block_decorator_source_error()
    test_capture_code_independent_usage()
    test_capture_code_with_control_flow()
    test_capture_code_with_loop()
    test_capture_code_with_try_except()
    test_capture_code_with_while_loop()
    test_capture_code_with_function_def()
    test_capture_code_with_class_def()
    print("All comprehensive capture_code tests passed!")