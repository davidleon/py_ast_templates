"""
Simple tests for the transformer module to improve coverage.
"""
import ast
from py_ast_templates.transformer import ContextSplicer


def test_context_splicer_basic():
    """Test basic ContextSplicer functionality."""
    splicer = ContextSplicer()
    
    # Test that changes_made starts as False
    assert not splicer.changes_made
    
    # Test visit method with non-Call node (should return as-is)
    name_node = ast.Name(id='test', ctx=ast.Load())
    result = splicer.visit(name_node)
    
    # Should return the same node
    assert result is name_node


def test_context_splicer_call_handling():
    """Test ContextSplicer handling of Call nodes."""
    splicer = ContextSplicer()
    
    # Test with a regular function call (should return as-is)
    call_node = ast.Call(
        func=ast.Name(id='regular_function', ctx=ast.Load()),
        args=[],
        keywords=[]
    )
    
    result = splicer.visit_Call(call_node)
    
    # Should return the same node for regular calls
    assert result is call_node


if __name__ == "__main__":
    test_context_splicer_basic()
    test_context_splicer_call_handling()
    print("All simple transformer tests passed!")