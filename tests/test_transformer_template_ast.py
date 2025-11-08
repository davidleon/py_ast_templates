import ast
import pytest
from py_ast_templates.core import Placeholder, source_preserving_decorator
from py_ast_templates.macro_system import macro_template
from py_ast_templates.transformer import TemplateASTTransformer, TemplateSyntaxError

# Define test templates for our unit tests
# These templates are designed to work with TemplateASTTransformer's limitations

@source_preserving_decorator
@macro_template
def simple_template(x: Placeholder[int]) -> ast.FunctionDef:
    """Simple template that only uses placeholders."""
    def _generated_function():
        return x
    return _generated_function

@source_preserving_decorator
@macro_template
def template_with_builtin(value: Placeholder[str]) -> ast.FunctionDef:
    """Template that uses a built-in function."""
    def _generated_function():
        return len(value)  # len is a built-in
    return _generated_function

@source_preserving_decorator
@macro_template
def template_with_special_names() -> ast.FunctionDef:
    """Template that uses special names."""
    def _generated_function():
        # These should be recognized as special names
        return ast.Constant(value=42)
    return _generated_function

@source_preserving_decorator
@macro_template
def template_with_undefined_var() -> ast.FunctionDef:
    """Template that references an undefined variable."""
    def _generated_function():
        return undefined_var  # This variable is not defined anywhere
    return _generated_function

@source_preserving_decorator
@macro_template
def template_with_global_keyword() -> ast.FunctionDef:
    """Template that uses global keyword."""
    def _generated_function():
        global some_global_var
        return some_global_var
    return _generated_function

@source_preserving_decorator
@macro_template
def template_with_nonlocal_keyword() -> ast.FunctionDef:
    """Template that uses nonlocal keyword."""
    def outer_function():
        some_var = 10
        def _generated_function():
            nonlocal some_var
            return some_var
        return _generated_function
    return outer_function()

def test_template_ast_transformer_initialization():
    """Test that TemplateASTTransformer initializes correctly."""
    user_args = {'x': 5}
    transformer = TemplateASTTransformer(
        template_name=f"{simple_template.__module__}.{simple_template.__name__}",
        user_args=user_args
    )
    
    assert transformer.template_name == f"{simple_template.__module__}.{simple_template.__name__}"
    assert transformer.user_args == user_args
    assert transformer.macro_context == {}
    assert len(transformer.scope_stack) == 1  # Should have initial global scope
    assert 'x' in transformer.current_placeholder_values  # x should be in placeholder values
    assert transformer.current_placeholder_values['x'] == 5

def test_template_ast_transformer_with_default_placeholder():
    """Test TemplateASTTransformer with a template that has a default placeholder value."""
    # Define a template with a default value
    @macro_template
    def template_with_default(y: Placeholder[int] = 10) -> ast.FunctionDef:
        def _generated_function():
            return y
        return _generated_function
    
    user_args = {}  # No args provided, should use default
    transformer = TemplateASTTransformer(
        template_name=f"{template_with_default.__module__}.{template_with_default.__name__}",
        user_args=user_args
    )
    
    assert 'y' in transformer.current_placeholder_values
    assert transformer.current_placeholder_values['y'] == 10

def test_template_ast_transformer_missing_required_placeholder():
    """Test TemplateASTTransformer with a missing required placeholder."""
    # Define a template without a default value
    @macro_template
    def template_without_default(z: Placeholder[int]) -> ast.FunctionDef:
        def _generated_function():
            return z
        return _generated_function
    
    user_args = {}  # No args provided, should raise ValueError
    with pytest.raises(ValueError) as excinfo:
        TemplateASTTransformer(
            template_name=f"{template_without_default.__module__}.{template_without_default.__name__}",
            user_args=user_args
        )
    
    assert "Missing required argument for Placeholder 'z'" in str(excinfo.value)

def test_template_ast_transformer_transform_simple():
    """Test TemplateASTTransformer.transform() with a simple template."""
    user_args = {'x': 42}
    transformer = TemplateASTTransformer(
        template_name=f"{simple_template.__module__}.{simple_template.__name__}",
        user_args=user_args
    )
    
    # Transform the template
    transformed_ast = transformer.transform()
    
    # Verify that we get a FunctionDef back with the correct name
    assert isinstance(transformed_ast, ast.FunctionDef)
    assert transformed_ast.name == "simple_template"  # TemplateASTTransformer transforms the entire template
    assert len(transformed_ast.decorator_list) == 0  # Decorators should be removed
    
    # Check that the inner function exists
    inner_function = None
    for node in transformed_ast.body:
        if isinstance(node, ast.FunctionDef) and node.name == "_generated_function":
            inner_function = node
            break
    
    assert inner_function is not None  # Should have the inner function

def test_template_ast_transformer_transform_with_builtin():
    """Test TemplateASTTransformer.transform() with a template that uses built-ins."""
    user_args = {'value': "hello"}
    transformer = TemplateASTTransformer(
        template_name=f"{template_with_builtin.__module__}.{template_with_builtin.__name__}",
        user_args=user_args
    )
    
    # Transform the template
    transformed_ast = transformer.transform()
    
    # Verify that we get a FunctionDef back with the correct name
    assert isinstance(transformed_ast, ast.FunctionDef)
    assert transformed_ast.name == "template_with_builtin"  # TemplateASTTransformer transforms the entire template
    assert len(transformed_ast.decorator_list) == 0  # Decorators should be removed
    
    # Check that the inner function exists
    inner_function = None
    for node in transformed_ast.body:
        if isinstance(node, ast.FunctionDef) and node.name == "_generated_function":
            inner_function = node
            break
    
    assert inner_function is not None  # Should have the inner function

def test_template_ast_transformer_transform_with_special_names():
    """Test TemplateASTTransformer.transform() with a template that uses special names."""
    user_args = {}
    transformer = TemplateASTTransformer(
        template_name=f"{template_with_special_names.__module__}.{template_with_special_names.__name__}",
        user_args=user_args
    )
    
    # Transform the template
    transformed_ast = transformer.transform()
    
    # Verify that we get a FunctionDef back with the correct name
    assert isinstance(transformed_ast, ast.FunctionDef)
    assert transformed_ast.name == "template_with_special_names"  # TemplateASTTransformer transforms the entire template
    assert len(transformed_ast.decorator_list) == 0  # Decorators should be removed
    
    # Check that the inner function exists
    inner_function = None
    for node in transformed_ast.body:
        if isinstance(node, ast.FunctionDef) and node.name == "_generated_function":
            inner_function = node
            break
    
    assert inner_function is not None  # Should have the inner function

def test_template_ast_transformer_undefined_variable_error():
    """Test that TemplateASTTransformer raises TemplateSyntaxError for undefined variables."""
    user_args = {}
    transformer = TemplateASTTransformer(
        template_name=f"{template_with_undefined_var.__module__}.{template_with_undefined_var.__name__}",
        user_args=user_args
    )

    with pytest.raises(TemplateSyntaxError) as excinfo:
        transformer.transform()
    
    assert "Unhandled variable 'undefined_var'" in str(excinfo.value)

def test_template_ast_transformer_global_keyword_error():
    """Test that TemplateASTTransformer raises TemplateSyntaxError for global keyword."""
    user_args = {}
    transformer = TemplateASTTransformer(
        template_name=f"{template_with_global_keyword.__module__}.{template_with_global_keyword.__name__}",
        user_args=user_args
    )

    with pytest.raises(TemplateSyntaxError) as excinfo:
        transformer.transform()
    
    assert "'global' keyword is not supported in macro templates." in str(excinfo.value)

def test_template_ast_transformer_nonlocal_keyword_error():
    """Test that TemplateASTTransformer raises TemplateSyntaxError for nonlocal keyword."""
    user_args = {}
    transformer = TemplateASTTransformer(
        template_name=f"{template_with_nonlocal_keyword.__module__}.{template_with_nonlocal_keyword.__name__}",
        user_args=user_args
    )

    with pytest.raises(TemplateSyntaxError) as excinfo:
        transformer.transform()
    
    assert "'nonlocal' keyword is not supported in macro templates." in str(excinfo.value)