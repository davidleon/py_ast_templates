"""
Meta-macro system for AST transformations.

This module provides infrastructure for compile-time AST transformations
that modify macro definitions before execution.
"""
import ast
import uuid
from typing import Dict, List, Callable, Any, Optional
from dataclasses import dataclass, field
from collections import defaultdict


@dataclass
class MetaMacroInfo:
    """Information about a registered meta-macro transformation."""
    name: str
    func: Callable
    priority: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if self.priority is None:
            self.priority = 0


class MetaMacroRegistry:
    """
    Registry for meta-macro transformations.
    
    Stores and manages meta-macro transformations that can be applied
    to macro ASTs during registration.
    """
    
    def __init__(self):
        self._meta_macros: Dict[str, MetaMacroInfo] = {}
        self._meta_macros_by_priority: List[MetaMacroInfo] = []
        
    def register_meta_macro(self, name: str, func: Callable, priority: int = 0, **metadata):
        """
        Register a meta-macro transformation.
        
        Args:
            name: Unique name for the meta-macro
            func: Function that takes (ast, metadata) and returns transformed ast
            priority: Priority for application order (higher = applied first)
            **metadata: Additional metadata for the meta-macro
        """
        meta_info = MetaMacroInfo(name=name, func=func, priority=priority, metadata=metadata)
        self._meta_macros[name] = meta_info
        
        # Keep sorted by priority (descending)
        self._meta_macros_by_priority.append(meta_info)
        self._meta_macros_by_priority.sort(key=lambda x: x.priority, reverse=True)
        
    def get_meta_macro(self, name: str) -> Optional[MetaMacroInfo]:
        """Get a registered meta-macro by name."""
        return self._meta_macros.get(name)
        
    def get_all_meta_macros(self) -> List[MetaMacroInfo]:
        """Get all registered meta-macros ordered by priority."""
        return list(self._meta_macros_by_priority)
        
    def unregister_meta_macro(self, name: str):
        """Remove a meta-macro from the registry."""
        if name in self._meta_macros:
            meta_info = self._meta_macros.pop(name)
            self._meta_macros_by_priority.remove(meta_info)
            
    def clear(self):
        """Clear all registered meta-macros."""
        self._meta_macros.clear()
        self._meta_macros_by_priority.clear()


class MetaMacroTransformer:
    """
    Applies meta-macro transformations to macro ASTs.
    
    Transforms macro ASTs by applying registered meta-macro transformations
    in priority order.
    """
    
    def __init__(self, registry: MetaMacroRegistry):
        self.registry = registry
        
    def transform_macro_ast(self, macro_ast: ast.AST, macro_metadata: Dict[str, Any]) -> ast.AST:
        """
        Apply all registered meta-macro transformations to a macro AST.
        
        Args:
            macro_ast: The AST of the macro to transform
            macro_metadata: Metadata about the macro being transformed
            
        Returns:
            Transformed AST with all applicable meta-macro transformations applied
        """
        transformed_ast = macro_ast
        
        # Apply all meta-macros in priority order
        for meta_info in self.registry.get_all_meta_macros():
            try:
                # Apply the transformation
                transformed_ast = meta_info.func(transformed_ast, macro_metadata)
            except Exception as e:
                raise RuntimeError(f"Error applying meta-macro '{meta_info.name}': {e}")
                
        return transformed_ast


# Global meta-macro registry
meta_macro_registry = MetaMacroRegistry()


def meta_macro_transform(name: str = None, priority: int = 0, **metadata):
    """
    Decorator to register a meta-macro transformation.
    
    Args:
        name: Optional name for the meta-macro (defaults to function name)
        priority: Priority for application order (higher = applied first)
        **metadata: Additional metadata for the meta-macro
        
    Example:
        @meta_macro_transform(name="auto_emit", priority=100)
        def transform_auto_emit(macro_ast, macro_metadata):
            # Transform structure template calls to auto-emission
            return transformed_ast
    """
    def decorator(func: Callable):
        # Use function name if no name provided
        meta_name = name or func.__name__
        
        # Register the meta-macro
        meta_macro_registry.register_meta_macro(
            name=meta_name,
            func=func,
            priority=priority,
            **metadata
        )
        
        return func
    
    return decorator


# Built-in meta-macro: Automatic Syntax Sugar for Structure Templates
@meta_macro_transform(name="auto_emit_structure_calls", priority=100)
def transform_auto_emit_structure_calls(macro_ast: ast.AST, macro_metadata: Dict[str, Any]) -> ast.AST:
    """
    Transform structure template calls within AST_ACCUMULATOR_BLOCK contexts
    to automatic emission calls with QUASI_QUOTE_BLOCK.
    
    This enables the automatic syntax sugar for structure templates.
    """
    # Only apply if auto_transform is enabled or if we're always applying it
    # For now, let's make it always apply for structure template calls in accumulator blocks
    # auto_transform = macro_metadata.get('auto_transform', False)
    # if not auto_transform:
    #     return macro_ast
    
    # Get the registry from metadata
    registry = macro_metadata.get('_current_registry', None)
    if registry is None:
        # Use the global registry as a fallback
        from .registry import template_registry
        registry = template_registry

    class AutoEmitTransformer(ast.NodeTransformer):
        def __init__(self, registry):
            super().__init__()
            self.in_accumulator_block = False
            self.registry = registry
            self.auto_var_counter = 0
            
        def visit_With(self, node: ast.With) -> ast.AST:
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
            
            # Visit the body if we're in an accumulator block
            if self.in_accumulator_block:
                new_body = []
                for stmt in node.body:
                    transformed_stmts = self.visit(stmt)
                    if isinstance(transformed_stmts, list):
                        # If visit returns a list of statements, extend the body
                        new_body.extend(transformed_stmts)
                    else:
                        # Otherwise, append the single statement
                        new_body.append(transformed_stmts)
            else:
                # Visit the body normally
                new_body = [self.visit(stmt) for stmt in node.body]
            
            # Restore the previous state
            self.in_accumulator_block = was_in_block
            
            # Update the node with the transformed body
            node.body = new_body
            return node

        def visit_Expr(self, node: ast.Expr) -> ast.AST:
            # Check if this is a call to a structure template within an accumulator block
            if (self.in_accumulator_block and 
                isinstance(node.value, ast.Call) and 
                isinstance(node.value.func, ast.Name)):
                
                func_name = node.value.func.id
                
                # Check if this function is a registered structure template
                if self._is_structure_template(func_name):
                    # Transform: assignment_template("x", 10)
                    # Into: 
                    #   nodes_auto_X = assignment_template("x", 10)
                    #   QUASI_QUOTE_BLOCK(nodes_auto_X)
                    
                    # Create a unique variable name
                    self.auto_var_counter += 1
                    auto_var_name = f"nodes_auto_{self.auto_var_counter}"
                    
                    # Create the assignment: nodes_auto_X = assignment_template("x", 10)
                    assign_node = ast.Assign(
                        targets=[ast.Name(id=auto_var_name, ctx=ast.Store())],
                        value=node.value  # The original Call node
                    )
                    
                    # Create the QUASI_QUOTE_BLOCK call: QUASI_QUOTE_BLOCK(nodes_auto_X)
                    qqb_call = ast.Call(
                        func=ast.Name(id='QUASI_QUOTE_BLOCK', ctx=ast.Load()),
                        args=[ast.Name(id=auto_var_name, ctx=ast.Load())],
                        keywords=[]
                    )
                    
                    # Return both statements as a list
                    return [assign_node, ast.Expr(value=qqb_call)]
            
            # Visit children normally
            return self.generic_visit(node)
            
        def _is_structure_template(self, func_name: str) -> bool:
            """
            Check if a function name corresponds to a registered structure template.
            """
            # Check against the registry to see if this is a registered template
            try:
                template_info = self.registry.get_template(func_name)
                # Check if it's a structure template (has _is_structure_template_wrapper attribute)
                if 'func' in template_info:
                    func = template_info['func']
                    return getattr(func, '_is_structure_template_wrapper', False)
                return False
            except ValueError:
                # Template not found in registry
                return False

    return AutoEmitTransformer(registry).visit(macro_ast)