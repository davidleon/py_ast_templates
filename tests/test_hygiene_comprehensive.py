"""
Comprehensive tests for the hygiene module to improve coverage to over 90%.
"""
import ast
import uuid
from py_ast_templates.hygiene import UniqueName, gensym, _HygienicSubstituter


def test_unique_name():
    """Test UniqueName class functionality."""
    # Test creation with default prefix
    unique_name = UniqueName("test")
    assert hasattr(unique_name, 'id')
    assert unique_name.id.startswith("__test_")
    assert len(unique_name.id) > len("__test_")
    
    # Test __repr__
    repr_str = repr(unique_name)
    assert "UniqueName" in repr_str
    assert unique_name.id in repr_str


def test_unique_name_with_empty_prefix():
    """Test UniqueName with empty prefix."""
    unique_name = UniqueName("")
    assert hasattr(unique_name, 'id')
    assert unique_name.id.startswith("___")
    assert len(unique_name.id) > len("___")


def test_gensym():
    """Test gensym function."""
    # Test with default prefix
    unique_name = gensym()
    assert isinstance(unique_name, UniqueName)
    assert unique_name.id.startswith("__temp_")
    
    # Test with custom prefix
    unique_name = gensym("custom")
    assert isinstance(unique_name, UniqueName)
    assert unique_name.id.startswith("__custom_")


def test_gensym_multiple_calls():
    """Test that gensym produces unique names."""
    name1 = gensym("test")
    name2 = gensym("test")
    
    assert isinstance(name1, UniqueName)
    assert isinstance(name2, UniqueName)
    assert name1.id != name2.id  # Should be different


def test_hygienic_substituter_init():
    """Test _HygienicSubstituter initialization."""
    substituter = _HygienicSubstituter("old_name", "new_name")
    assert substituter.old_name == "old_name"
    assert substituter.new_name == "new_name"


def test_hygienic_substituter_visit_name_match():
    """Test _HygienicSubstituter visit_Name with matching name."""
    substituter = _HygienicSubstituter("old_var", "new_var")
    
    # Create a Name node with matching id
    name_node = ast.Name(id='old_var', ctx=ast.Load())
    
    result = substituter.visit_Name(name_node)
    
    # Should return a Call node for hygienic substitution
    assert isinstance(result, ast.Call)
    assert isinstance(result.func, ast.Name)
    assert result.func.id == '__PPTMS_HYGIENIC_SUBSTITUTION__'
    assert len(result.args) == 2
    assert isinstance(result.args[0], ast.Constant)
    assert result.args[0].value == 'new_var'
    assert isinstance(result.args[1], ast.Constant)
    assert result.args[1].value == 'Load'


def test_hygienic_substituter_visit_name_no_match():
    """Test _HygienicSubstituter visit_Name with non-matching name."""
    substituter = _HygienicSubstituter("old_var", "new_var")
    
    # Create a Name node with non-matching id
    name_node = ast.Name(id='different_var', ctx=ast.Load())
    
    result = substituter.visit_Name(name_node)
    
    # Should return the original node unchanged
    assert result is name_node


def test_hygienic_substituter_visit_name_store_context():
    """Test _HygienicSubstituter visit_Name with Store context."""
    substituter = _HygienicSubstituter("old_var", "new_var")
    
    # Create a Name node with matching id and Store context
    name_node = ast.Name(id='old_var', ctx=ast.Store())
    
    result = substituter.visit_Name(name_node)
    
    # Should return a Call node for hygienic substitution
    assert isinstance(result, ast.Call)
    assert isinstance(result.func, ast.Name)
    assert result.func.id == '__PPTMS_HYGIENIC_SUBSTITUTION__'
    assert len(result.args) == 2
    assert isinstance(result.args[0], ast.Constant)
    assert result.args[0].value == 'new_var'
    assert isinstance(result.args[1], ast.Constant)
    assert result.args[1].value == 'Store'


def test_hygienic_substituter_visit_name_del_context():
    """Test _HygienicSubstituter visit_Name with Del context."""
    substituter = _HygienicSubstituter("old_var", "new_var")
    
    # Create a Name node with matching id and Del context
    name_node = ast.Name(id='old_var', ctx=ast.Del())
    
    result = substituter.visit_Name(name_node)
    
    # Should return a Call node for hygienic substitution
    assert isinstance(result, ast.Call)
    assert isinstance(result.func, ast.Name)
    assert result.func.id == '__PPTMS_HYGIENIC_SUBSTITUTION__'
    assert len(result.args) == 2
    assert isinstance(result.args[0], ast.Constant)
    assert result.args[0].value == 'new_var'
    assert isinstance(result.args[1], ast.Constant)
    assert result.args[1].value == 'Del'


def test_hygienic_substituter_generic_visit():
    """Test _HygienicSubstituter generic_visit for other node types."""
    substituter = _HygienicSubstituter("old_var", "new_var")
    
    # Test with a Constant node
    const_node = ast.Constant(value=42)
    result = substituter.generic_visit(const_node)
    
    # Should return the same node
    assert result is const_node


def test_hygienic_substituter_visit_other_node():
    """Test _HygienicSubstituter visit for other node types."""
    substituter = _HygienicSubstituter("old_var", "new_var")
    
    # Test with a Constant node
    const_node = ast.Constant(value=42)
    result = substituter.visit(const_node)
    
    # Should return the same node through generic_visit
    assert result is const_node


def test_unique_name_id_uniqueness():
    """Test that UniqueName IDs are unique."""
    name1 = UniqueName("test")
    name2 = UniqueName("test")
    
    assert name1.id != name2.id  # Should be different due to uuid


def test_gensym_prefix_handling():
    """Test gensym with various prefix values."""
    # Test with normal prefix
    name1 = gensym("normal")
    assert "normal" in name1.id
    
    # Test with empty prefix
    name2 = gensym("")
    assert "__" in name2.id
    
    # Test with None prefix (should use default)
    name3 = gensym()
    assert "temp" in name3.id


def test_unique_name_edge_cases():
    """Test UniqueName with edge case inputs."""
    # Test with special characters
    name1 = UniqueName("special-chars")
    assert "special-chars" in name1.id
    
    # Test with numbers
    name2 = UniqueName("123")
    assert "123" in name2.id


if __name__ == "__main__":
    test_unique_name()
    test_unique_name_with_empty_prefix()
    test_gensym()
    test_gensym_multiple_calls()
    test_hygienic_substituter_init()
    test_hygienic_substituter_visit_name_match()
    test_hygienic_substituter_visit_name_no_match()
    test_hygienic_substituter_visit_name_store_context()
    test_hygienic_substituter_visit_name_del_context()
    test_hygienic_substituter_generic_visit()
    test_hygienic_substituter_visit_other_node()
    test_unique_name_id_uniqueness()
    test_gensym_prefix_handling()
    test_unique_name_edge_cases()
    print("All comprehensive hygiene tests passed!")