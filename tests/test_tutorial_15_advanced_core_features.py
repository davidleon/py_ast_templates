"""
Test cases for Tutorial 15: Advanced Core Features - Placeholders and Literal Quoting

These tests verify that the advanced core features work as described in the tutorial.
"""

import ast
from py_ast_templates import macro_template, ast_template, AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK, literal_quote
from py_ast_templates.core import Placeholder
from py_ast_templates.macro_system import MacroExpander


def test_literal_quote_functionality():
    """Test literal_quote functionality as described in the tutorial."""
    
    # Test with a list
    list_ast = literal_quote([1, 2, 3, 4, 5])
    assert isinstance(list_ast, ast.Constant) or isinstance(list_ast, ast.List)
    
    # Test with a string
    str_ast = literal_quote("Hello, literal_quote!")
    assert isinstance(str_ast, ast.Constant)
    assert str_ast.value == "Hello, literal_quote!"
    
    # Test with a dictionary
    dict_ast = literal_quote({"key1": "value1", "key2": 42})
    assert isinstance(dict_ast, (ast.Dict, ast.Constant))
    
    # Test with a number
    num_ast = literal_quote(42)
    assert isinstance(num_ast, ast.Constant)
    assert num_ast.value == 42


def test_literal_quote_in_macro_context():
    """Test literal_quote usage in a macro context."""
    
    @macro_template
    def literal_quote_macro():
        with AST_ACCUMULATOR_BLOCK():
            # literal_quote directly converts Python objects to AST nodes
            data_ast = literal_quote([1, 2, 3, 4, 5])
            QUASI_QUOTE_BLOCK(ast.Assign(
                targets=[ast.Name(id='my_list', ctx=ast.Store())],
                value=data_ast
            ))
            
            # literal_quote with a string
            str_ast = literal_quote("Hello, literal_quote!")
            QUASI_QUOTE_BLOCK(ast.Assign(
                targets=[ast.Name(id='my_string', ctx=ast.Store())],
                value=str_ast
            ))

    expander = MacroExpander(global_context=globals())
    source = "literal_quote_macro()"
    result, _ = expander.expand_macros(source)
    
    # Check that all literal values were properly converted and included
    assert "my_list = [1, 2, 3, 4, 5]" in result
    assert "my_string = 'Hello, literal_quote!'" in result


def test_ast_template_with_placeholders():
    """Test ast_template functionality (Placeholder is just a type hint)."""
    
    @ast_template
    def simple_template(name, count):
        """
        Template using parameters with type hints.
        """
        print(f"Processing {name} with count {count}")
        result = []
        for i in range(count):
            result.append(f"Item {i}")
        return result

    # Test the template directly with specific values
    result = simple_template.apply(name="TestUser", count=2)
    
    # Verify we get a list of AST nodes
    assert isinstance(result, list)
    assert len(result) > 0  # Should have generated some AST nodes


def test_combined_features_macro():
    """Test combining features as in the tutorial."""
    
    @macro_template
    def combined_features_demo(name: str, count: int):
        """
        Combine different features.
        """
        with AST_ACCUMULATOR_BLOCK():
            # Use literal_quote for hardcoded data
            hardcoded_data = literal_quote([name] * count)
            QUASI_QUOTE_BLOCK(ast.Assign(
                targets=[ast.Name(id='repeated_items', ctx=ast.Store())],
                value=hardcoded_data
            ))
            
            # Create a print statement using literal_quote value
            QUASI_QUOTE_BLOCK(ast.Expr(
                value=ast.Call(
                    func=ast.Name(id='print', ctx=ast.Load()),
                    args=[ast.Constant(value=f"Name: {name}, Count: {count}")],
                    keywords=[]
                )
            ))

    expander = MacroExpander(global_context=globals())
    source = "combined_features_demo('TestUser', 3)"
    result, _ = expander.expand_macros(source)
    
    # Check that the generated code contains the expected elements
    assert "repeated_items = ['TestUser', 'TestUser', 'TestUser']" in result
    assert "Name: TestUser, Count: 3" in result


def test_placeholder_type_hint_only():
    """Test that Placeholder is primarily for type hints."""
    
    # In the actual implementation, Placeholder is mainly for type hints
    # The functionality is handled by the ast_template system
    @ast_template
    def template_with_type_hints(
        name: str,  # Instead of Placeholder[str]
        count: int  # Instead of Placeholder[int]
    ):
        print(f"Processing {name} with count {count}")

    # This should work the same as with Placeholder annotations
    result = template_with_type_hints.apply(name="Test", count=5)
    assert isinstance(result, list)
    assert len(result) > 0