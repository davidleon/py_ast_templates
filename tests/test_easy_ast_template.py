"""
Test cases for the Easy AST Template System
"""
import ast
import pytest
from py_ast_templates.easy_ast import easy_ast_template


"""
Test cases for the Easy AST Template System
"""
import ast
import pytest
from py_ast_templates.easy_ast import easy_ast_template


@easy_ast_template
def generate_query(table, columns=None):
    """Write normal Python code that becomes AST nodes."""
    if columns is None:
        query = f"SELECT * FROM {table}"
    else:
        query = f"SELECT {', '.join(columns)} FROM {table}"
    print(query)


def test_easy_ast_template_basic():
    """Test basic functionality of easy AST template."""
    # Test with columns provided
    ast_nodes = generate_query("users", ["id", "name"])
    assert isinstance(ast_nodes, list), "Should return a list of AST nodes"
    assert len(ast_nodes) > 0, "Should return at least one AST node"
    for node in ast_nodes:
        assert isinstance(node, ast.AST), "Each item should be an AST node"


def test_easy_ast_template_default():
    """Test easy AST template with default parameters."""
    # Test with default columns (None)
    ast_nodes = generate_query("products")
    assert isinstance(ast_nodes, list), "Should return a list of AST nodes"
    assert len(ast_nodes) > 0, "Should return at least one AST node"


def test_easy_ast_template_positional_args():
    """Test easy AST template with positional arguments."""
    # Test with positional arguments
    ast_nodes = generate_query("orders", ["customer_id", "order_date", "total"])
    assert isinstance(ast_nodes, list), "Should return a list of AST nodes"
    assert len(ast_nodes) > 0, "Should return at least one AST node"


def test_easy_ast_template_multiple_calls():
    """Test that multiple calls work independently."""
    # Call multiple times with different parameters
    nodes1 = generate_query("users", ["id", "name"])
    nodes2 = generate_query("products", ["name", "price"])
    nodes3 = generate_query("orders")
    
    assert len(nodes1) > 0, "First call should generate nodes"
    assert len(nodes2) > 0, "Second call should generate nodes"
    assert len(nodes3) > 0, "Third call should generate nodes"
    
    # They should be different
    assert nodes1 != nodes2, "Different inputs should produce different ASTs"


if __name__ == "__main__":
    pytest.main([__file__])