"""
Shared utilities for handling quasi_quote_literal context managers.
This module provides common logic that can be used by both the MacroExpander
and structure template transformers to ensure consistent handling of quasi_quote_literal.
"""

import ast
import pickle
from typing import List, Any

def handle_quasi_quote_literal(node: ast.With, item: ast.withitem) -> ast.Assign:
    """
    Handle quasi_quote_literal context manager transformation.
    
    This function transforms a 'with quasi_quote_literal() as target:' statement
    into an assignment that assigns the body nodes directly to the target variable.
    
    Args:
        node: The ast.With node to transform
        item: The ast.withitem containing the quasi_quote_literal context expression
        
    Returns:
        An ast.Assign node that assigns the body nodes to the target variable
        
    Raises:
        ValueError: If the quasi_quote_literal usage is invalid
    """
    # Extract the target variable name if present
    target_var_name = None
    if item.optional_vars:
        if isinstance(item.optional_vars, ast.Name):
            target_var_name = item.optional_vars.id
        else:
            raise ValueError("quasi_quote_literal 'as' target must be a simple variable name")
    
    # Check if quasi_quote_literal was called with a string argument
    if isinstance(item.context_expr, ast.Call) and item.context_expr.args:
        if len(item.context_expr.args) == 1 and isinstance(item.context_expr.args[0], ast.Constant) and isinstance(item.context_expr.args[0].value, str):
            target_var_name = item.context_expr.args[0].value
        else:
            raise ValueError("quasi_quote_literal argument must be a string literal for target_var_name")
    
    # If no target variable name is specified, raise an error
    if not target_var_name:
        raise ValueError("quasi_quote_literal must be used with 'as <variable_name>' syntax or a string literal argument for target_var_name")
    
    # Create an assignment node that assigns the body of the with statement to the target variable
    # The body should be a list of serialized AST nodes that can be deserialized later
    # This is necessary because AST statements cannot be directly put into expression contexts
    serialized_nodes = []
    for body_node in node.body:
        # Serialize each AST node
        serialized_node = pickle.dumps(body_node)
        # Create a Constant node containing the serialized data
        const_node = ast.Constant(value=serialized_node)
        # Copy location information to the constant node
        if hasattr(body_node, 'lineno'):
            const_node.lineno = body_node.lineno
        if hasattr(body_node, 'col_offset'):
            const_node.col_offset = body_node.col_offset
        # If there are end line numbers, preserve them too
        if hasattr(body_node, 'end_lineno'):
            const_node.end_lineno = body_node.end_lineno
        if hasattr(body_node, 'end_col_offset'):
            const_node.end_col_offset = body_node.end_col_offset
        serialized_nodes.append(const_node)
    
    # Create the assignment with a list of serialized nodes
    list_node = ast.List(elts=serialized_nodes, ctx=ast.Load())
    # Copy location information to the list node
    if hasattr(node, 'lineno'):
        list_node.lineno = node.lineno
    if hasattr(node, 'col_offset'):
        list_node.col_offset = node.col_offset
    if hasattr(node, 'end_lineno'):
        list_node.end_lineno = node.end_lineno
    if hasattr(node, 'end_col_offset'):
        list_node.end_col_offset = node.end_col_offset
    
    assign_node = ast.Assign(
        targets=[ast.Name(id=target_var_name, ctx=ast.Store())],
        value=list_node
    )
    # Copy location information from the original node if available
    if hasattr(node, 'lineno'):
        assign_node.lineno = node.lineno
    if hasattr(node, 'col_offset'):
        assign_node.col_offset = node.col_offset
    if hasattr(node, 'end_lineno'):
        assign_node.end_lineno = node.end_lineno
    if hasattr(node, 'end_col_offset'):
        assign_node.end_col_offset = node.end_col_offset
    
    ast.fix_missing_locations(assign_node)
    
    return assign_node