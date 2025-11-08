"""
Comprehensive tests for the transformer module to improve coverage to over 90%.
"""
import ast
from py_ast_templates.transformer import ContextSplicer, TemplateASTTransformer
from py_ast_templates.core import Placeholder, source_preserving_decorator
from py_ast_templates.registry import template_registry, macro_template
from py_ast_templates.hygiene import gensym
from py_ast_templates.quoting import AST_ACCUMULATOR_BLOCK


# Define a test template for the transformer tests
@source_preserving_decorator
@macro_template
def _test_template(value: Placeholder[str]):
    with AST_ACCUMULATOR_BLOCK():
        pass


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


def test_template_ast_transformer_init():
    """Test TemplateASTTransformer initialization."""
    transformer = TemplateASTTransformer(
        template_name='_test_template',
        user_args={'value': 5}
    )
    
    assert transformer.template_name == '_test_template'
    assert transformer.user_args == {'value': 5}
    assert len(transformer.scope_stack) == 1


def test_template_ast_transformer_push_pop_scope():
    """Test scope management."""
    transformer = TemplateASTTransformer(
        template_name='_test_template',
        user_args={'value': 5}
    )
    
    initial_stack_size = len(transformer.scope_stack)
    
    transformer._push_scope()
    assert len(transformer.scope_stack) == initial_stack_size + 1
    
    transformer._pop_scope()
    assert len(transformer.scope_stack) == initial_stack_size


def test_template_ast_transformer_pop_scope_guard():
    """Test that _pop_scope doesn't pop the initial global scope."""
    transformer = TemplateASTTransformer(
        template_name='_test_template',
        user_args={'value': 5}
    )
    
    # Pop the initial scope (should not actually pop due to guard)
    initial_stack_size = len(transformer.scope_stack)
    transformer._pop_scope()
    
    # Should still have at least one scope
    assert len(transformer.scope_stack) >= 1


def test_template_ast_transformer_interpret_dynamic_expressions():
    """Test the _interpret_dynamic_expressions method."""
    transformer = TemplateASTTransformer(
        template_name='_test_template',
        user_args={'value': 'test_value'}
    )
    
    # Add value to current placeholder values
    transformer.current_placeholder_values['placeholder_value'] = 'test_value'
    
    # Test with a name that should be replaced (not in scope)
    name_node = ast.Name(id='placeholder_value', ctx=ast.Load())
    result = transformer._interpret_dynamic_expressions(name_node)
    
    # Should return a Constant node with the value
    assert isinstance(result, ast.Constant)
    assert result.value == 'test_value'


def test_template_ast_transformer_interpret_local_variable():
    """Test interpretation of local variables."""
    transformer = TemplateASTTransformer(
        template_name='_test_template',
        user_args={'value': 'test_value'}
    )
    
    # Add to current scope to mark as local
    transformer.scope_stack[-1]['locals'].add('local_var')
    
    # Test with a local variable name
    name_node = ast.Name(id='local_var', ctx=ast.Load())
    result = transformer._interpret_dynamic_expressions(name_node)
    
    # Should return the original name since it's a local variable
    assert isinstance(result, ast.Name)
    assert result.id == 'local_var'


def test_template_ast_transformer_interpret_special_names():
    """Test interpretation of special names."""
    transformer = TemplateASTTransformer(
        template_name='_test_template',
        user_args={'value': 'test_value'}
    )
    
    # Test with 'ast' which should be preserved
    name_node = ast.Name(id='ast', ctx=ast.Load())
    result = transformer._interpret_dynamic_expressions(name_node)
    
    # Should return the original name since it's a special name
    assert isinstance(result, ast.Name)
    assert result.id == 'ast'


def test_template_ast_transformer_interpret_builtin():
    """Test interpretation of built-ins."""
    transformer = TemplateASTTransformer(
        template_name='_test_template',
        user_args={'value': 'test_value'}
    )
    
    # Test with a built-in name
    name_node = ast.Name(id='len', ctx=ast.Load())
    result = transformer._interpret_dynamic_expressions(name_node)
    
    # Should return the original name since it's a built-in
    assert isinstance(result, ast.Name)
    assert result.id == 'len'


def test_template_ast_transformer_interpret_non_load_context():
    """Test that non-Load contexts are not processed."""
    transformer = TemplateASTTransformer(
        template_name='_test_template',
        user_args={'value': 'test_value'}
    )
    
    # Add value to current placeholder values (use a different name to avoid scope conflict)
    transformer.current_placeholder_values['test_placeholder'] = 'test_value'
    
    # Test with Store context (should not be processed by _interpret_dynamic_expressions)
    # Note: visit_Name doesn't check context - context check is in visit method
    # For non-Load context names, we should call the visit method instead
    name_node = ast.Name(id='test_placeholder', ctx=ast.Store())
    result = transformer.visit(name_node)
    
    # Should return the original name since it's not in Load context
    assert isinstance(result, ast.Name)
    assert result.id == 'test_placeholder'
    assert isinstance(result.ctx, ast.Store)


def test_template_ast_transformer_visit_non_name():
    """Test that non-Name nodes are processed by generic_visit."""
    transformer = TemplateASTTransformer(
        template_name='_test_template',
        user_args={'value': 'test_value'}
    )
    
    # Test with a Constant node
    const_node = ast.Constant(value=42)
    result = transformer.visit(const_node)
    
    # Should return the same node
    assert result is const_node


def test_template_ast_transformer_visit_name_load_context():
    """Test visit_Name with Load context."""
    transformer = TemplateASTTransformer(
        template_name='_test_template',
        user_args={'value': 'test_value'}
    )
    
    # Add value to current placeholder values (use a different name to avoid scope conflict)
    transformer.current_placeholder_values['test_placeholder'] = 'test_value'
    
    # Test with Name in Load context - call visit method which will call visit_Name
    name_node = ast.Name(id='test_placeholder', ctx=ast.Load())
    result = transformer.visit(name_node)
    
    # Should return a Constant with the value
    assert isinstance(result, ast.Constant)
    assert result.value == 'test_value'


def test_template_ast_transformer_visit_name_non_load_context():
    """Test visit_Name with non-Load context."""
    transformer = TemplateASTTransformer(
        template_name='_test_template',
        user_args={'value': 'test_value'}
    )
    
    # Add value to current placeholder values (use a different name to avoid scope conflict)
    transformer.current_placeholder_values['test_placeholder'] = 'test_value'
    
    # Test with Name in Store context - call visit method which will NOT call visit_Name
    name_node = ast.Name(id='test_placeholder', ctx=ast.Store())
    result = transformer.visit(name_node)
    
    # Should return the original name since it's not in Load context
    assert isinstance(result, ast.Name)
    assert isinstance(result.ctx, ast.Store)


if __name__ == "__main__":
    test_context_splicer_basic()
    test_context_splicer_hygienic_substitution_with_proper_args()
    test_context_splicer_store_context()
    test_context_splicer_del_context()
    test_context_splicer_invalid_context()
    test_context_splicer_invalid_args()
    test_context_splicer_non_hygienic_call()
    test_template_ast_transformer_init()
    test_template_ast_transformer_push_pop_scope()
    test_template_ast_transformer_pop_scope_guard()
    test_template_ast_transformer_interpret_dynamic_expressions()
    test_template_ast_transformer_interpret_local_variable()
    test_template_ast_transformer_interpret_special_names()
    test_template_ast_transformer_interpret_builtin()
    test_template_ast_transformer_interpret_non_load_context()
    test_template_ast_transformer_visit_non_name()
    test_template_ast_transformer_visit_name_load_context()
    test_template_ast_transformer_visit_name_non_load_context()
    print("All comprehensive transformer tests passed!")