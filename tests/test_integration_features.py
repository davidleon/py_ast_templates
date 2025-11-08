"""
Integration test showing both features working together
"""
"""
Integration test showing both features working together
"""
import ast
import pytest
from py_ast_templates.easy_ast import easy_ast_template
from py_ast_templates.capture_code import CAPTURE_CODE, capture_code_block


# --- Feature 1: Easy AST Template System ---

@easy_ast_template
def generate_query(table, columns=None):
    """Write normal Python code that becomes AST nodes."""
    if columns is None:
        query = f"SELECT * FROM {table}"
    else:
        query = f"SELECT {', '.join(columns)} FROM {table}"
    print(query)


@easy_ast_template
def generate_insert(table, values):
    """Generate an INSERT statement."""
    columns = list(values.keys())
    query = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join([repr(values[col]) for col in columns])})"
    print(query)


# --- Feature 2: Enhanced CAPTURE_CODE ---

@capture_code_block
def sample_business_logic():
    """Sample business logic captured as AST."""
    user_id = 123
    username = "john_doe"
    if user_id > 0:
        print(f"Processing user: {username}")
    else:
        print("Invalid user ID")


def test_integration():
    """Test both features working together."""
    # Test 1: Easy AST Template System
    query_nodes = generate_query("users", ["id", "name", "email"])
    insert_nodes = generate_insert("users", {"name": "John", "email": "john@example.com"})
    
    # Test 2: Enhanced CAPTURE_CODE
    business_logic_nodes = sample_business_logic
    
    # Test 3: Verify all return AST nodes
    all_nodes = [query_nodes, insert_nodes, business_logic_nodes]
    for nodes in all_nodes:
        assert isinstance(nodes, list), "Should be a list"
        assert all(isinstance(node, ast.AST) for node in nodes), "All items should be AST nodes"


if __name__ == "__main__":
    pytest.main([__file__])