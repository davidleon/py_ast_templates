"""
Test the improved registry system to make sure it's more intuitive to use.
"""
import pytest
from py_ast_templates.registry import TemplateMacroRegistry, template_registry, macro_template, create_isolated_registry
from py_ast_templates.core import Placeholder, source_preserving_decorator
from py_ast_templates.quoting import AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK
from py_ast_templates.macro_system import MacroExpander
import ast


# Define a global macro template for tests that expect it to exist
@source_preserving_decorator
@macro_template
def example_macro_template1(value: Placeholder[int]):
    """A simple test macro template."""
    with AST_ACCUMULATOR_BLOCK():
        # Create an AST node and emit it
        result_ast = ast.Assign(
            targets=[ast.Name(id='result', ctx=ast.Store())],
            value=ast.Constant(value=value * 2)
        )
        QUASI_QUOTE_BLOCK(result_ast)


def test_registry_scoping():
    """Test that registry scoping works correctly."""
    # Create a new registry instance
    new_registry = TemplateMacroRegistry()
    
    # Add a template to the new registry
    def scoped_template(x: Placeholder[int]):
        with AST_ACCUMULATOR_BLOCK():
            result_ast = ast.Assign(
                targets=[ast.Name(id='scoped_result', ctx=ast.Store())],
                value=ast.Constant(value=x + 1)
            )
            QUASI_QUOTE_BLOCK(result_ast)
    
    new_registry.register_template("scoped_template", scoped_template)
    
    # Verify it's in the new registry
    assert "scoped_template" in new_registry.templates
    
    # Verify it's not in the global registry
    assert "scoped_template" not in template_registry.templates
    
    print("Registry scoping test passed!")


def test_registry_backup_restore():
    """Test that backup and restore work correctly."""
    # Create an isolated registry for this test
    registry = create_isolated_registry()
    
    # Add a template
    def temp_template(x: Placeholder[int]):
        with AST_ACCUMULATOR_BLOCK():
            result_ast = ast.Assign(
                targets=[ast.Name(id='temp', ctx=ast.Store())],
                value=ast.Constant(value=x)
            )
            QUASI_QUOTE_BLOCK(result_ast)
    
    registry.register_template("temp_template", temp_template)
    
    # Backup
    backup = registry.backup()
    
    # Add another template
    def another_template(x: Placeholder[int]):
        with AST_ACCUMULATOR_BLOCK():
            result_ast = ast.Assign(
                targets=[ast.Name(id='another', ctx=ast.Store())],
                value=ast.Constant(value=x * 2)
            )
            QUASI_QUOTE_BLOCK(result_ast)
    
    registry.register_template("another_template", another_template)
    
    templates_with_new = registry.list_templates()
    assert "temp_template" in templates_with_new
    assert "another_template" in templates_with_new
    
    # Restore
    registry.restore(backup)
    
    templates_after_restore = registry.list_templates()
    assert "temp_template" in templates_after_restore
    assert "another_template" not in templates_after_restore
    
    print("Registry backup/restore test passed!")


def test_macro_expander_with_custom_registry():
    """Test that MacroExpander can work with a custom registry."""
    # Create an isolated registry
    custom_registry = create_isolated_registry()
    
    # Define and register a macro in the custom registry (different name to avoid conflicts)
    def custom_example_macro_template1(value: Placeholder[int]):
        """A simple test macro template for custom registry."""
        with AST_ACCUMULATOR_BLOCK():
            # Create an AST node and emit it
            result_ast = ast.Assign(
                targets=[ast.Name(id='result', ctx=ast.Store())],
                value=ast.Constant(value=value * 2)
            )
            QUASI_QUOTE_BLOCK(result_ast)
    
    custom_registry.register_template("custom_example_macro_template1", custom_example_macro_template1)
    
    # Create a MacroExpander with the custom registry
    expander = MacroExpander(macro_registry=custom_registry)
    
    # Test that the macro is available in the custom registry
    test_source = "custom_example_macro_template1(5)"
    expanded_code, _ = expander.expand_macros(test_source)
    
    # Check that the macro was expanded correctly
    assert "result" in expanded_code
    assert "10" in expanded_code  # 5 * 2 = 10
    
    print("MacroExpander with custom registry test passed!")


def test_macro_template_registration():
    """Test macro template registration."""
    # Create an isolated registry
    registry = create_isolated_registry()
    
    # Define a macro template
    def local_example_macro_template1(value: Placeholder[int]):
        """A simple test macro template."""
        with AST_ACCUMULATOR_BLOCK():
            # Create an AST node and emit it
            result_ast = ast.Assign(
                targets=[ast.Name(id='result', ctx=ast.Store())],
                value=ast.Constant(value=value * 2)
            )
            QUASI_QUOTE_BLOCK(result_ast)
    
    # Register it with full name like the registry would
    full_name = "test_registry_improvements.local_example_macro_template1"
    registry.register_template(full_name, local_example_macro_template1)
    
    # Verify it's registered
    templates = registry.list_templates()
    assert full_name in templates
    
    # Get template info
    template_info = registry.get_template(full_name)
    assert "func" in template_info
    assert template_info["func"] == local_example_macro_template1
    
    print("Macro template registration test passed!")


def test_simple_name_lookup():
    """Test simple name lookup."""
    # Create an isolated registry
    registry = create_isolated_registry()
    
    # Define a macro template
    def local_example_macro_template1(value: Placeholder[int]):
        """A simple test macro template."""
        with AST_ACCUMULATOR_BLOCK():
            # Create an AST node and emit it
            result_ast = ast.Assign(
                targets=[ast.Name(id='result', ctx=ast.Store())],
                value=ast.Constant(value=value * 2)
            )
            QUASI_QUOTE_BLOCK(result_ast)
    
    # Register it with full name
    full_name = "test_registry_improvements.local_example_macro_template1"
    simple_name = "local_example_macro_template1"
    registry.register_template(full_name, local_example_macro_template1)
    
    # Test simple name lookup
    template_info = registry.get_template_by_simple_name(simple_name)
    assert template_info["func"] == local_example_macro_template1
    
    print("Simple name lookup test passed!")


def test_helpful_error_messages():
    """Test that helpful error messages are provided for missing templates."""
    # Create an isolated registry
    registry = create_isolated_registry()
    
    # Try to get a non-existent template
    try:
        registry.get_template("non_existent_template")
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "not found" in str(e)
        assert "non_existent_template" in str(e)
    
    print("Helpful error messages test passed!")


@pytest.mark.registry_test
def test_macro_template_registration_global():
    """Test that our test macro template is properly registered in global registry."""
    # Check that our template is registered
    templates = template_registry.list_templates()
    assert 'example_macro_template1' in templates


@pytest.mark.registry_test
def test_simple_name_lookup_global():
    """Test that we can look up templates by simple name in global registry."""
    template_info = template_registry.get_template('example_macro_template1')
    assert template_info is not None
    assert 'func' in template_info


@pytest.mark.registry_test
def test_helpful_error_messages_global():
    """Test that helpful error messages are provided for missing templates."""
    with pytest.raises(ValueError) as exc_info:
        template_registry.get_template('non_existent_template')
    
    error_message = str(exc_info.value)
    assert "Available templates" in error_message
    assert "non_existent_template" in error_message