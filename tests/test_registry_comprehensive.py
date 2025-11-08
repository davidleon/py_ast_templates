import ast
import sys
import os


from py_ast_templates.registry import TemplateMacroRegistry, macro_template, macro_template_class, create_isolated_registry
from py_ast_templates.core import Placeholder, source_preserving_decorator
from py_ast_templates.quoting import AST_ACCUMULATOR_BLOCK

import pytest

# Define test templates at module level for proper registration
def simple_test_template_func(value: Placeholder[int]):
    """A simple test macro template."""
    with AST_ACCUMULATOR_BLOCK():
        result = value * 2
        return result

def complex_test_template_func(x: Placeholder[int], y: Placeholder[str]):
    """A complex test macro template with multiple parameters."""
    with AST_ACCUMULATOR_BLOCK():
        combined = f"{y}: {x}"
        return combined

class TestMacroClassFunc:
    """A test macro class."""
    def __call__(self, value: Placeholder[int]):
        """Execute the macro."""
        with AST_ACCUMULATOR_BLOCK():
            result = value + 10
            return result


def test_template_macro_registry_init():
    """Test TemplateMacroRegistry initialization."""
    registry = TemplateMacroRegistry()
    assert isinstance(registry.templates, dict)
    assert len(registry.templates) == 0


def test_template_macro_registry_register_template():
    """Test TemplateMacroRegistry register_template method."""
    registry = TemplateMacroRegistry()
    
    def test_func():
        pass
    
    registry.register_template('test_func', test_func)
    
    assert 'test_func' in registry.templates
    assert registry.templates['test_func']['func'] is test_func


def test_template_macro_registry_get_template():
    """Test TemplateMacroRegistry get_template method."""
    registry = TemplateMacroRegistry()
    
    def test_func():
        pass
    
    registry.register_template('test_func', test_func)
    
    template = registry.get_template('test_func')
    assert template['func'] is test_func


def test_template_macro_registry_get_template_not_found():
    """Test TemplateMacroRegistry get_template method with non-existent template."""
    registry = TemplateMacroRegistry()
    
    # First register a template so we have something to show in the error
    def test_func():
        pass
    
    registry.register_template('test_func', test_func)
    
    try:
        registry.get_template('non_existent')
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "not found" in str(e)
        assert "Available templates" in str(e)


def test_template_macro_registry_register_class_template():
    """Test TemplateMacroRegistry register_class_template method."""
    registry = TemplateMacroRegistry()
    
    class TestClass:
        pass
    
    registry.register_class_template('TestClass', TestClass)
    
    assert 'TestClass' in registry.templates
    assert registry.templates['TestClass']['cls'] is TestClass
    assert registry.templates['TestClass']['is_class_template'] is True


def test_template_macro_registry_list_templates():
    """Test TemplateMacroRegistry list_templates method."""
    registry = TemplateMacroRegistry()
    
    def test_func():
        pass
    
    registry.register_template('test_func', test_func)
    
    templates = registry.list_templates()
    assert 'test_func' in templates


def test_template_macro_registry_get_template_by_simple_name():
    """Test TemplateMacroRegistry get_template_by_simple_name method."""
    registry = TemplateMacroRegistry()
    
    def test_func():
        pass
    
    registry.register_template('module.test_func', test_func)
    
    template = registry.get_template_by_simple_name('test_func')
    assert template['func'] is test_func


def test_macro_template_decorator():
    """Test macro_template decorator."""
    isolated_registry = create_isolated_registry()
    
    @macro_template(registry=isolated_registry)
    def local_simple_test_template(value: Placeholder[int]):
        with AST_ACCUMULATOR_BLOCK():
            result = value * 2
            return result

    @macro_template(registry=isolated_registry)
    def local_complex_test_template(x: Placeholder[int], y: Placeholder[str]):
        with AST_ACCUMULATOR_BLOCK():
            combined = f"{y}: {x}"
            return combined
    
    # Check that our test templates are registered in the isolated registry
    assert 'local_simple_test_template' in isolated_registry.templates
    assert 'local_complex_test_template' in isolated_registry.templates


def test_macro_template_class_decorator():
    """Test macro_template_class decorator."""
    isolated_registry = create_isolated_registry()
    
    class LocalTestMacroClass:
        def __call__(self, value: Placeholder[int]):
            with AST_ACCUMULATOR_BLOCK():
                result = value + 10
                return result
    
    macro_template_class(LocalTestMacroClass, registry=isolated_registry)
    
    # Check that our test class is registered in the isolated registry
    assert 'LocalTestMacroClass' in isolated_registry.templates


def test_template_registration_with_metadata():
    """Test that templates are registered with proper metadata."""
    isolated_registry = create_isolated_registry()
    
    @macro_template(registry=isolated_registry)
    def local_simple_test_template(value: Placeholder[int]):
        with AST_ACCUMULATOR_BLOCK():
            result = value * 2
            return result
    
    # Check simple_test_template metadata
    template_info = isolated_registry.get_template('local_simple_test_template')
    assert 'func' in template_info
    assert 'args_metadata' in template_info
    assert 'simple_name' in template_info
    assert template_info['simple_name'] == 'local_simple_test_template'
    
    # Check args_metadata
    args_metadata = template_info['args_metadata']
    assert 'value' in args_metadata
    assert args_metadata['value']['type'] is int
    assert args_metadata['value']['is_placeholder'] is True


def test_template_registration_with_complex_metadata():
    """Test that complex templates are registered with proper metadata."""
    isolated_registry = create_isolated_registry()
    
    @macro_template(registry=isolated_registry)
    def local_complex_test_template(x: Placeholder[int], y: Placeholder[str]):
        with AST_ACCUMULATOR_BLOCK():
            combined = f"{y}: {x}"
            return combined
    
    # Check complex_test_template metadata
    template_info = isolated_registry.get_template('local_complex_test_template')
    assert 'func' in template_info
    assert 'args_metadata' in template_info
    assert 'simple_name' in template_info
    assert template_info['simple_name'] == 'local_complex_test_template'
    
    # Check args_metadata
    args_metadata = template_info['args_metadata']
    assert 'x' in args_metadata
    assert 'y' in args_metadata
    assert args_metadata['x']['type'] is int
    assert args_metadata['x']['is_placeholder'] is True
    assert args_metadata['y']['type'] is str
    assert args_metadata['y']['is_placeholder'] is True


def test_class_template_registration():
    """Test that class templates are registered with proper metadata."""
    isolated_registry = create_isolated_registry()
    
    class LocalTestMacroClass:
        def __call__(self, value: Placeholder[int]):
            with AST_ACCUMULATOR_BLOCK():
                result = value + 10
                return result
    
    macro_template_class(LocalTestMacroClass, registry=isolated_registry)
    
    # Check TestMacroClass metadata
    template_info = isolated_registry.get_template('LocalTestMacroClass')
    assert 'cls' in template_info
    assert 'is_class_template' in template_info
    assert template_info['is_class_template'] is True
    assert 'simple_name' in template_info
    assert template_info['simple_name'] == 'LocalTestMacroClass'


def test_registry_error_messages():
    """Test that registry provides helpful error messages."""
    # Create a local registry for this test
    registry = TemplateMacroRegistry()

    # Manually register test templates with the local registry
    def local_simple_test_template(value: Placeholder[int]):
        with AST_ACCUMULATOR_BLOCK():
            result = value * 2
            return result
    registry.register_template('simple_test_template', local_simple_test_template)

    def local_complex_test_template(x: Placeholder[int], y: Placeholder[str]):
        with AST_ACCUMULATOR_BLOCK():
            combined = f"{y}: {x}"
            return combined
    registry.register_template('complex_test_template', local_complex_test_template)

    try:
        registry.get_template('definitely_non_existent_template')
        assert False, "Should have raised ValueError"
    except ValueError as e:
        error_msg = str(e)
        assert "not found" in error_msg
        assert "Available templates" in error_msg
        # Should list some available templates
        assert "simple_test_template" in error_msg and "complex_test_template" in error_msg


if __name__ == "__main__":
    test_template_macro_registry_init()
    test_template_macro_registry_register_template()
    test_template_macro_registry_get_template()
    test_template_macro_registry_get_template_not_found()
    test_template_macro_registry_register_class_template()
    test_template_macro_registry_list_templates()
    test_template_macro_registry_get_template_by_simple_name()
    test_macro_template_decorator()
    test_macro_template_class_decorator()
    test_template_registration_with_metadata()
    test_template_registration_with_complex_metadata()
    test_class_template_registration()
    test_registry_error_messages()
    print("All comprehensive registry tests passed!")