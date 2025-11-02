"""
Test cases for the Enhanced CAPTURE_CODE functionality
"""
import ast
import pytest
from py_ast_templates.capture_code import CAPTURE_CODE, capture_code_block


def test_capture_code_basic():
    """Test basic CAPTURE_CODE functionality."""
    # Test basic CAPTURE_CODE instantiation
    capture = CAPTURE_CODE()
    assert hasattr(capture, 'auto_capture'), "Should have auto_capture attribute"
    assert capture.auto_capture == False, "Default auto_capture should be False"
    
    # Test with auto_capture=True
    capture_auto = CAPTURE_CODE(auto_capture=True)
    assert capture_auto.auto_capture == True, "auto_capture should be True when set"


def test_capture_code_context_manager():
    """Test CAPTURE_CODE as a context manager."""
    capture = CAPTURE_CODE()
    
    # Test context manager protocol
    with capture as captured_ast:
        # This should work without errors
        assert isinstance(captured_ast, list), "Context manager should return a list"
        assert len(captured_ast) == 0, "Initially should be empty"


def test_capture_code_block_decorator():
    """Test capture_code_block decorator."""
    @capture_code_block
    def sample_code():
        x = 10
        y = x + 5
        print(y)
    
    # Should return a list of AST nodes
    assert isinstance(sample_code, list), "Should return a list of AST nodes"
    assert len(sample_code) > 0, "Should contain AST nodes"
    for node in sample_code:
        assert isinstance(node, ast.AST), "Each item should be an AST node"


def test_capture_code_with_auto_capture():
    """Test CAPTURE_CODE with auto_capture parameter."""
    # Test that auto_capture parameter is correctly stored
    capture1 = CAPTURE_CODE(auto_capture=False)
    capture2 = CAPTURE_CODE(auto_capture=True)
    
    assert capture1.auto_capture == False, "auto_capture should be False"
    assert capture2.auto_capture == True, "auto_capture should be True"


if __name__ == "__main__":
    pytest.main([__file__])