"""
Comprehensive tests for the transformer module ContextSplicer to improve coverage.
"""
import ast
from py_ast_templates.transformer import ContextSplicer


def test_context_splicer_basic():
    """Test basic ContextSplicer functionality."""
    splicer = ContextSplicer()
    
    # Test initial state
    assert not splicer.changes_made
    assert splicer.unique_name_map == {}
    
    # Test visit with a regular node (should return as-is)
    name_node = ast.Name(id='test_var', ctx=ast.Load())
    result = splicer.visit(name_node)
    assert result is name_node


def test_context_splicer_hygienic_substitution_with_proper_args():
    """Test ContextSplicer handling of proper __PPTMS_HYGIENIC_SUBSTITUTION__ calls."""
    splicer = ContextSplicer()
    
    # Create a call to __PPTMS_HYGIENIC_SUBSTITUTION__ with proper arguments
    call_node = ast.Call(
        func=ast.Name(id='__PPTMS_HYGIENIC_SUBSTITUTION__', ctx=ast.Load()),
        args=[
            ast.Constant(value='original_name'),
            ast.Constant(value='Load')
        ],
        keywords=[]
    )
    
    result = splicer.visit_Call(call_node)
    
    # Should return a Name node with unique name and Load context
    assert isinstance(result, ast.Name)
    assert result.ctx.__class__.__name__ == 'Load'
    # The result id should contain the original name but will be prefixed with __spliced_
    assert splicer.changes_made


def test_context_splicer_store_context():
    """Test ContextSplicer with Store context."""
    splicer = ContextSplicer()
    
    call_node = ast.Call(
        func=ast.Name(id='__PPTMS_HYGIENIC_SUBSTITUTION__', ctx=ast.Load()),
        args=[
            ast.Constant(value='original_name'),
            ast.Constant(value='Store')
        ],
        keywords=[]
    )
    
    result = splicer.visit_Call(call_node)
    
    # Should return a Name node with Store context
    assert isinstance(result, ast.Name)
    assert result.ctx.__class__.__name__ == 'Store'


def test_context_splicer_del_context():
    """Test ContextSplicer with Del context."""
    splicer = ContextSplicer()
    
    call_node = ast.Call(
        func=ast.Name(id='__PPTMS_HYGIENIC_SUBSTITUTION__', ctx=ast.Load()),
        args=[
            ast.Constant(value='original_name'),
            ast.Constant(value='Del')
        ],
        keywords=[]
    )
    
    result = splicer.visit_Call(call_node)
    
    # Should return a Name node with Del context
    assert isinstance(result, ast.Name)
    assert result.ctx.__class__.__name__ == 'Del'


def test_context_splicer_invalid_context():
    """Test ContextSplicer with invalid context."""
    splicer = ContextSplicer()
    
    call_node = ast.Call(
        func=ast.Name(id='__PPTMS_HYGIENIC_SUBSTITUTION__', ctx=ast.Load()),
        args=[
            ast.Constant(value='original_name'),
            ast.Constant(value='Invalid')
        ],
        keywords=[]
    )
    
    result = splicer.visit_Call(call_node)
    
    # Should return a Name node with Load context as default
    assert isinstance(result, ast.Name)
    assert result.ctx.__class__.__name__ == 'Load'


def test_context_splicer_invalid_args():
    """Test ContextSplicer with invalid arguments."""
    splicer = ContextSplicer()
    
    # Call with wrong number of arguments
    call_node = ast.Call(
        func=ast.Name(id='__PPTMS_HYGIENIC_SUBSTITUTION__', ctx=ast.Load()),
        args=[
            ast.Constant(value='original_name')
        ],
        keywords=[]
    )
    
    result = splicer.visit_Call(call_node)
    
    # Should return the original call since it doesn't match expected format
    assert isinstance(result, ast.Call)


def test_context_splicer_non_hygienic_call():
    """Test that non-hygienic calls are handled properly."""
    splicer = ContextSplicer()
    
    # Call to a different function
    call_node = ast.Call(
        func=ast.Name(id='other_function', ctx=ast.Load()),
        args=[],
        keywords=[]
    )
    
    result = splicer.visit_Call(call_node)
    
    # Should return the original call
    assert result is call_node


def test_context_splicer_consistent_mapping():
    """Test that the same original name maps to the same unique name."""
    splicer = ContextSplicer()
    
    # Create two calls with the same original name
    call_node1 = ast.Call(
        func=ast.Name(id='__PPTMS_HYGIENIC_SUBSTITUTION__', ctx=ast.Load()),
        args=[
            ast.Constant(value='original_name'),
            ast.Constant(value='Load')
        ],
        keywords=[]
    )
    
    call_node2 = ast.Call(
        func=ast.Name(id='__PPTMS_HYGIENIC_SUBSTITUTION__', ctx=ast.Load()),
        args=[
            ast.Constant(value='original_name'),
            ast.Constant(value='Load')
        ],
        keywords=[]
    )
    
    result1 = splicer.visit_Call(call_node1)
    result2 = splicer.visit_Call(call_node2)
    
    # Both should map to the same unique name
    assert result1.id == result2.id


if __name__ == "__main__":
    test_context_splicer_basic()
    test_context_splicer_hygienic_substitution_with_proper_args()
    test_context_splicer_store_context()
    test_context_splicer_del_context()
    test_context_splicer_invalid_context()
    test_context_splicer_invalid_args()
    test_context_splicer_non_hygienic_call()
    test_context_splicer_consistent_mapping()
    print("All comprehensive context splicer tests passed!")