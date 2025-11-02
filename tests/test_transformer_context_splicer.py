import ast
import pytest
import uuid
from py_ast_templates.transformer import ContextSplicer

def test_context_splicer_initialization():
    """Test that ContextSplicer initializes correctly."""
    splicer = ContextSplicer()
    assert splicer.changes_made == False
    assert splicer.unique_name_map == {}

def test_context_splicer_visit_call_with_hygienic_substitution():
    """Test ContextSplicer's handling of __PPTMS_HYGIENIC_SUBSTITUTION__ calls."""
    splicer = ContextSplicer()
    
    # Create a call node that matches the hygienic substitution pattern
    call_node = ast.Call(
        func=ast.Name(id='__PPTMS_HYGIENIC_SUBSTITUTION__', ctx=ast.Load()),
        args=[
            ast.Constant(value='original_var'),
            ast.Constant(value='Load')
        ],
        keywords=[]
    )
    
    # Process the call node
    result = splicer.visit(call_node)
    
    # Verify that changes were made
    assert splicer.changes_made == True
    
    # Verify that a unique name was generated and mapped
    assert 'original_var' in splicer.unique_name_map
    assert splicer.unique_name_map['original_var'].startswith('__spliced_')
    
    # Verify that the result is a Name node with the new unique name
    assert isinstance(result, ast.Name)
    assert result.id == splicer.unique_name_map['original_var']
    assert isinstance(result.ctx, ast.Load)

def test_context_splicer_visit_call_with_hygienic_substitution_store_context():
    """Test ContextSplicer's handling of __PPTMS_HYGIENIC_SUBSTITUTION__ calls with Store context."""
    splicer = ContextSplicer()
    
    # Create a call node that matches the hygienic substitution pattern with Store context
    call_node = ast.Call(
        func=ast.Name(id='__PPTMS_HYGIENIC_SUBSTITUTION__', ctx=ast.Load()),
        args=[
            ast.Constant(value='original_var'),
            ast.Constant(value='Store')
        ],
        keywords=[]
    )
    
    # Process the call node
    result = splicer.visit(call_node)
    
    # Verify that the result is a Name node with Store context
    assert isinstance(result, ast.Name)
    assert isinstance(result.ctx, ast.Store)

def test_context_splicer_visit_call_with_hygienic_substitution_del_context():
    """Test ContextSplicer's handling of __PPTMS_HYGIENIC_SUBSTITUTION__ calls with Del context."""
    splicer = ContextSplicer()
    
    # Create a call node that matches the hygienic substitution pattern with Del context
    call_node = ast.Call(
        func=ast.Name(id='__PPTMS_HYGIENIC_SUBSTITUTION__', ctx=ast.Load()),
        args=[
            ast.Constant(value='original_var'),
            ast.Constant(value='Del')
        ],
        keywords=[]
    )
    
    # Process the call node
    result = splicer.visit(call_node)
    
    # Verify that the result is a Name node with Del context
    assert isinstance(result, ast.Name)
    assert isinstance(result.ctx, ast.Del)

def test_context_splicer_visit_call_with_existing_mapping():
    """Test ContextSplicer reuses existing mappings for the same original name."""
    splicer = ContextSplicer()
    
    # Pre-populate the unique name map
    original_uuid = uuid.uuid4().hex[:8]
    splicer.unique_name_map['original_var'] = f'__spliced_{original_uuid}__'
    splicer.changes_made = True  # Reset to simulate existing mapping
    
    # Create a call node
    call_node = ast.Call(
        func=ast.Name(id='__PPTMS_HYGIENIC_SUBSTITUTION__', ctx=ast.Load()),
        args=[
            ast.Constant(value='original_var'),
            ast.Constant(value='Load')
        ],
        keywords=[]
    )
    
    # Process the call node
    result = splicer.visit(call_node)
    
    # Verify that no new changes were marked (since we're reusing existing mapping)
    # Note: changes_made might still be True from the pre-population
    
    # Verify that the same unique name is used
    assert result.id == f'__spliced_{original_uuid}__'

def test_context_splicer_visit_call_with_unknown_context():
    """Test ContextSplicer's handling of unknown context types."""
    splicer = ContextSplicer()
    
    # Create a call node with an unknown context type
    call_node = ast.Call(
        func=ast.Name(id='__PPTMS_HYGIENIC_SUBSTITUTION__', ctx=ast.Load()),
        args=[
            ast.Constant(value='original_var'),
            ast.Constant(value='Unknown')
        ],
        keywords=[]
    )
    
    # Process the call node
    result = splicer.visit(call_node)
    
    # Should fall back to Load context
    assert isinstance(result, ast.Name)
    assert isinstance(result.ctx, ast.Load)

def test_context_splicer_visit_call_non_hygienic():
    """Test ContextSplicer's handling of regular function calls."""
    splicer = ContextSplicer()
    
    # Create a regular function call
    call_node = ast.Call(
        func=ast.Name(id='regular_function', ctx=ast.Load()),
        args=[ast.Constant(value='arg1')],
        keywords=[]
    )
    
    # Process the call node
    result = splicer.visit(call_node)
    
    # Should return the same node unchanged
    assert result is call_node
    assert splicer.changes_made == False

def test_context_splicer_visit_non_call():
    """Test ContextSplicer's handling of non-Call nodes."""
    splicer = ContextSplicer()
    
    # Create a Name node
    name_node = ast.Name(id='variable', ctx=ast.Load())
    
    # Process the node
    result = splicer.visit(name_node)
    
    # Should return the same node unchanged
    assert result is name_node
    assert splicer.changes_made == False