"""
Extension Macro System - User-defined macro extensions that can override auto_transform behavior

This module provides infrastructure for user-defined macro extensions that can be 
used to transform macro calls in flexible ways.
"""
import ast
from typing import Dict, List, Callable, Any, Optional, Union
from dataclasses import dataclass, field


@dataclass
class ExtensionMacroInfo:
    """Information about a registered extension macro transformation."""
    name: str
    func: Callable  # The user-defined transformation function
    priority: int = 100
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if self.priority is None:
            self.priority = 100


class ExtensionMacroRegistry:
    """
    Registry for user-defined extension macro transformations.
    
    Stores and manages extension macro transformations that can be applied
    to macro ASTs during registration and expansion.
    """
    
    def __init__(self):
        self._extension_macros: Dict[str, ExtensionMacroInfo] = {}
        self._extension_macros_by_priority: List[ExtensionMacroInfo] = []
        
    def register_extension_macro(self, name: str, func: Callable, priority: int = 100, **metadata):
        """
        Register a user-defined extension macro transformation.
        
        Args:
            name: Unique name for the extension macro
            func: Function that takes (ast_call_node) and returns transformed ast node(s)
            priority: Priority for application order (higher = applied first)
            **metadata: Additional metadata for the extension macro
        """
        extension_info = ExtensionMacroInfo(name=name, func=func, priority=priority, metadata=metadata)
        self._extension_macros[name] = extension_info
        
        # Keep sorted by priority (descending)
        self._extension_macros_by_priority.append(extension_info)
        self._extension_macros_by_priority.sort(key=lambda x: x.priority, reverse=True)
        
    def get_extension_macro(self, name: str) -> Optional[ExtensionMacroInfo]:
        """Get a registered extension macro by name."""
        return self._extension_macros.get(name)
        
    def get_all_extension_macros(self) -> List[ExtensionMacroInfo]:
        """Get all registered extension macros ordered by priority."""
        return list(self._extension_macros_by_priority)
        
    def unregister_extension_macro(self, name: str):
        """Remove an extension macro from the registry."""
        if name in self._extension_macros:
            extension_info = self._extension_macros.pop(name)
            self._extension_macros_by_priority.remove(extension_info)
            
    def clear(self):
        """Clear all registered extension macros."""
        self._extension_macros.clear()
        self._extension_macros_by_priority.clear()


# Global extension macro registry
extension_macro_registry = ExtensionMacroRegistry()


def macro_extension(name: str = None, priority: int = 100, **metadata):
    """
    Decorator to register a user-defined extension macro transformation.
    
    Args:
        name: Optional name for the extension macro (defaults to function name)
        priority: Priority for application order (higher = applied first)
        **metadata: Additional metadata for the extension macro
        
    Example:
        @macro_extension(name="direct_call", priority=150)
        def transform_direct_call(call_node):
            # Transform: direct_call(func, *args) -> func(*args)
            return ast.Call(func=call_node.args[0], args=call_node.args[1:], keywords=call_node.keywords)
    """
    def decorator(func: Callable):
        # Use function name if no name provided
        extension_name = name or func.__name__
        
        # Register the extension macro
        extension_macro_registry.register_extension_macro(
            name=extension_name,
            func=func,
            priority=priority,
            **metadata
        )
        
        return func
    
    return decorator


class ExtensionMacroTransformer:
    """
    Applies user-defined extension macro transformations to macro ASTs.
    
    Transforms macro ASTs by applying registered extension macro transformations
    in priority order.
    """
    
    def __init__(self, registry: ExtensionMacroRegistry = None):
        self.registry = registry if registry is not None else extension_macro_registry
        self.var_counter = 0  # For generating unique variable names
        self.in_accumulator_block = False  # Track if we're in an accumulator block
        
    def transform_macro_ast(self, macro_ast: ast.AST) -> ast.AST:
        """
        Apply all registered extension macro transformations to a macro AST.
        
        Args:
            macro_ast: The AST of the macro to transform
            
        Returns:
            Transformed AST with all applicable extension macro transformations applied
        """
        # Reset state
        self.var_counter = 0
        self.in_accumulator_block = False
        
        # Visit the AST and apply transformations
        result = self.visit(macro_ast)
        
        # Fix missing locations for all nodes in the result
        ast.fix_missing_locations(result)
        
        return result
    
    def visit(self, node: ast.AST) -> Union[ast.AST, List[ast.AST]]:
        """Visit and transform AST nodes."""
        if isinstance(node, ast.AST):
            # Get the visitor method for this node type
            method = getattr(self, f'visit_{node.__class__.__name__}', self.generic_visit)
            return method(node)
        elif isinstance(node, list):
            # Process list of nodes
            new_nodes = []
            for item in node:
                result = self.visit(item)
                if isinstance(result, list):
                    new_nodes.extend(result)
                else:
                    new_nodes.append(result)
            return new_nodes
        else:
            return node
    
    def generic_visit(self, node: ast.AST) -> Union[ast.AST, List[ast.AST]]:
        """Generic visitor that visits all child nodes."""
        for field, old_value in ast.iter_fields(node):
            if isinstance(old_value, list):
                new_values = []
                for value in old_value:
                    new_val = self.visit(value)
                    if isinstance(new_val, list):
                        new_values.extend(new_val)
                    else:
                        new_values.append(new_val)
                setattr(node, field, new_values)
            elif isinstance(old_value, ast.AST):
                new_val = self.visit(old_value)
                setattr(node, field, new_val)
        return node
    
    def visit_With(self, node: ast.With) -> Union[ast.AST, List[ast.AST]]:
        """Visit With nodes to track accumulator blocks."""
        # Check if this is an AST_ACCUMULATOR_BLOCK context
        was_in_block = self.in_accumulator_block
        for item in node.items:
            if (isinstance(item.context_expr, ast.Name) and 
                item.context_expr.id == 'AST_ACCUMULATOR_BLOCK'):
                self.in_accumulator_block = True
                break
            elif (isinstance(item.context_expr, ast.Call) and 
                  isinstance(item.context_expr.func, ast.Name) and
                  item.context_expr.func.id == 'AST_ACCUMULATOR_BLOCK'):
                self.in_accumulator_block = True
                break
        
        # Visit children
        result = self.generic_visit(node)
        
        # Restore previous state
        self.in_accumulator_block = was_in_block
        
        return result
    
    def visit_Call(self, node: ast.Call) -> Union[ast.AST, List[ast.AST]]:
        """Visit Call nodes and apply extension macro transformations."""
        # Check if this is a call to a registered extension macro
        if isinstance(node.func, ast.Name):
            func_name = node.func.id
            
            # Check if this function is a registered extension macro
            extension_info = self.registry.get_extension_macro(func_name)
            if extension_info:
                try:
                    # Apply the user-defined transformation
                    result = extension_info.func(node)
                    
                    # Ensure all generated nodes have location information
                    if isinstance(result, list):
                        for item in result:
                            if hasattr(item, 'lineno') and not hasattr(item, 'lineno'):
                                item.lineno = getattr(node, 'lineno', 1)
                            if hasattr(item, 'col_offset') and not hasattr(item, 'col_offset'):
                                item.col_offset = getattr(node, 'col_offset', 0)
                            # Fix missing locations recursively
                            ast.fix_missing_locations(item)
                    elif isinstance(result, ast.AST):
                        if hasattr(result, 'lineno') and not hasattr(result, 'lineno'):
                            result.lineno = getattr(node, 'lineno', 1)
                        if hasattr(result, 'col_offset') and not hasattr(result, 'col_offset'):
                            result.col_offset = getattr(node, 'col_offset', 0)
                        # Fix missing locations
                        ast.fix_missing_locations(result)
                    
                    return result
                except Exception as e:
                    print(f"Error applying extension macro '{func_name}': {e}")
                    # Return the original node if transformation fails
                    return self.generic_visit(node)
        
        # Not an extension macro call, visit children normally
        return self.generic_visit(node)
    
    def generate_unique_var_name(self, prefix: str = "nodes_auto") -> str:
        """Generate a unique variable name."""
        self.var_counter += 1
        return f"{prefix}_{self.var_counter}"
    
    def create_assignment_and_qqb(self, func_call_node: ast.Call, var_name: str = None) -> List[ast.AST]:
        """
        Create assignment and QUASI_QUOTE_BLOCK call for a function call.
        
        Args:
            func_call_node: The function call to wrap
            var_name: Optional variable name (will generate unique if None)
            
        Returns:
            List of AST nodes: [assignment_node, qqb_call_node]
        """
        if var_name is None:
            var_name = self.generate_unique_var_name()
        
        # Create assignment: var_name = func_call
        assignment = ast.Assign(
            targets=[ast.Name(id=var_name, ctx=ast.Store())],
            value=func_call_node
        )
        
        # Copy location information from the original call node to the assignment
        if hasattr(func_call_node, 'lineno'):
            assignment.lineno = func_call_node.lineno
            assignment.col_offset = func_call_node.col_offset
        
        # Create QUASI_QUOTE_BLOCK call: QUASI_QUOTE_BLOCK(var_name)
        qqb_call = ast.Expr(value=ast.Call(
            func=ast.Name(id='QUASI_QUOTE_BLOCK', ctx=ast.Load()),
            args=[ast.Name(id=var_name, ctx=ast.Load())],
            keywords=[]
        ))
        
        # Copy location information from the original call node to the qqb call
        if hasattr(func_call_node, 'lineno'):
            qqb_call.lineno = func_call_node.lineno
            qqb_call.col_offset = func_call_node.col_offset
        
        return [assignment, qqb_call]
    
    def is_in_accumulator_block(self) -> bool:
        """Check if we're currently in an accumulator block."""
        return self.in_accumulator_block