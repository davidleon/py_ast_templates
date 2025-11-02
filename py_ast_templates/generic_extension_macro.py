"""
Generic Extension Macro System for AST Transformations

This module provides a flexible framework for user-defined AST transformations
that can be integrated into the macro expansion process at any stage.
"""
import ast
from typing import Dict, List, Callable, Any, Optional, Union, Type
from dataclasses import dataclass, field


@dataclass
class GenericExtensionMacro:
    """
    A generic extension macro that can transform any AST node.
    
    This is more flexible than the previous approach as it can:
    - Transform any type of AST node, not just Call nodes
    - Apply conditions for when to apply the transformation
    - Integrate at different stages of the macro expansion process
    """
    name: str
    # The transformation function: takes an AST node and returns transformed node(s)
    transformer: Callable[[ast.AST], Union[ast.AST, List[ast.AST], None]]
    # Optional filter function to determine when to apply the transformation
    condition: Optional[Callable[[ast.AST], bool]] = None
    # Priority for application order (higher = applied first)
    priority: int = 100
    # Metadata for the extension macro
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def should_apply(self, node: ast.AST) -> bool:
        """Check if this extension macro should be applied to the given node."""
        if self.condition is None:
            return True
        return self.condition(node)
    
    def apply(self, node: ast.AST) -> Union[ast.AST, List[ast.AST], None]:
        """Apply the transformation to the given node."""
        try:
            return self.transformer(node)
        except Exception as e:
            print(f"Error applying extension macro '{self.name}': {e}")
            return None


class GenericExtensionMacroRegistry:
    """
    Registry for generic extension macros that can transform any AST nodes.
    
    This registry is more powerful than the previous one because it:
    - Can register transformations for any AST node type
    - Supports conditional application
    - Integrates with the macro expansion process
    """
    
    def __init__(self):
        # Store extension macros by name
        self._macros: Dict[str, GenericExtensionMacro] = {}
        # Store macros by priority for ordered application
        self._macros_by_priority: List[GenericExtensionMacro] = []
        # Store macros by node type for efficient lookup
        self._macros_by_node_type: Dict[Type[ast.AST], List[GenericExtensionMacro]] = {}
        
    def register_macro(self, macro: GenericExtensionMacro):
        """Register a generic extension macro."""
        self._macros[macro.name] = macro
        self._macros_by_priority.append(macro)
        self._macros_by_priority.sort(key=lambda x: x.priority, reverse=True)
        
    def register_simple_macro(self, name: str, node_type: Type[ast.AST], 
                            transformer: Callable, priority: int = 100, **metadata):
        """
        Register a simple extension macro for a specific node type.
        
        This is a convenience method for common use cases.
        """
        def condition(node: ast.AST) -> bool:
            return isinstance(node, node_type)
            
        macro = GenericExtensionMacro(
            name=name,
            transformer=transformer,
            condition=condition,
            priority=priority,
            metadata=metadata
        )
        self.register_macro(macro)
        
    def get_macro(self, name: str) -> Optional[GenericExtensionMacro]:
        """Get a registered extension macro by name."""
        return self._macros.get(name)
        
    def get_macros_for_node(self, node: ast.AST) -> List[GenericExtensionMacro]:
        """Get all extension macros that should be applied to the given node."""
        applicable_macros = []
        for macro in self._macros_by_priority:
            if macro.should_apply(node):
                applicable_macros.append(macro)
        return applicable_macros
        
    def get_all_macros(self) -> List[GenericExtensionMacro]:
        """Get all registered extension macros ordered by priority."""
        return list(self._macros_by_priority)
        
    def unregister_macro(self, name: str):
        """Remove an extension macro from the registry."""
        if name in self._macros:
            macro = self._macros.pop(name)
            self._macros_by_priority.remove(macro)
            
    def clear(self):
        """Clear all registered extension macros."""
        self._macros.clear()
        self._macros_by_priority.clear()


# Global extension macro registry
generic_extension_registry = GenericExtensionMacroRegistry()


def generic_macro_extension(name: str = None, node_type: Type[ast.AST] = None,
                          condition: Callable = None, priority: int = 100, **metadata):
    """
    Decorator to register a generic extension macro.
    
    This decorator is more flexible than the previous one because it:
    - Can target any AST node type, not just Call nodes
    - Supports conditional application
    - Integrates with the macro expansion process
    
    Args:
        name: Optional name for the extension macro (defaults to function name)
        node_type: Optional AST node type to target (if not using condition)
        condition: Optional function to determine when to apply (node -> bool)
        priority: Priority for application order (higher = applied first)
        **metadata: Additional metadata for the extension macro
        
    Example:
        @generic_macro_extension(name="auto_emit", node_type=ast.Call, priority=150)
        def transform_auto_emit(call_node):
            # Transform calls to auto_emit macro
            return transformed_nodes
            
        @generic_macro_extension(name="add_logging", condition=lambda node: isinstance(node, ast.FunctionDef))
        def add_logging_to_functions(func_node):
            # Add logging to function definitions
            return modified_func_node
    """
    def decorator(func: Callable):
        # Use function name if no name provided
        extension_name = name or func.__name__
        
        # Create condition function
        if condition is not None:
            final_condition = condition
        elif node_type is not None:
            def final_condition(node: ast.AST) -> bool:
                return isinstance(node, node_type)
        else:
            # No condition - apply to all nodes
            final_condition = None
            
        # Create the extension macro
        macro = GenericExtensionMacro(
            name=extension_name,
            transformer=func,
            condition=final_condition,
            priority=priority,
            metadata=metadata
        )
        
        # Register the extension macro
        generic_extension_registry.register_macro(macro)
        
        return func
    
    return decorator


class GenericExtensionMacroTransformer:
    """
    Applies generic extension macro transformations during macro expansion.
    
    This transformer is integrated into the macro expansion process and:
    - Applies extension macros at the appropriate stages
    - Handles node-to-node and node-to-list transformations
    - Maintains context information
    """
    
    def __init__(self, registry: GenericExtensionMacroRegistry = None):
        self.registry = registry if registry is not None else generic_extension_registry
        self.var_counter = 0  # For generating unique variable names
        self.context_stack = []  # For tracking context (e.g., in accumulator blocks)
        
    def push_context(self, context: str):
        """Push a context onto the context stack."""
        self.context_stack.append(context)
        
    def pop_context(self) -> Optional[str]:
        """Pop a context from the context stack."""
        return self.context_stack.pop() if self.context_stack else None
        
    def get_current_context(self) -> Optional[str]:
        """Get the current context."""
        return self.context_stack[-1] if self.context_stack else None
        
    def is_in_accumulator_block(self) -> bool:
        """Check if we're currently in an accumulator block."""
        return 'accumulator_block' in self.context_stack
        
    def transform_ast(self, ast_node: ast.AST) -> ast.AST:
        """
        Apply all registered extension macro transformations to an AST node.
        
        This method is called during the macro expansion process to apply
        user-defined transformations.
        """
        # Visit the AST and apply transformations
        return self.visit(ast_node)
    
    def visit(self, node: ast.AST) -> Union[ast.AST, List[ast.AST]]:
        """Visit and transform AST nodes."""
        if isinstance(node, ast.AST):
            # Apply extension macros that match this node
            result = self.apply_extension_macros(node)
            if result is not None:
                return result
                
            # If no extension macro applied, visit children normally
            return self.generic_visit(node)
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
    
    def apply_extension_macros(self, node: ast.AST) -> Optional[Union[ast.AST, List[ast.AST]]]:
        """
        Apply all applicable extension macros to the given node.
        
        Returns the transformed node(s) if any macro was applied, None otherwise.
        """
        # Get all extension macros that should be applied to this node
        applicable_macros = self.registry.get_macros_for_node(node)
        
        if not applicable_macros:
            return None
            
        # Apply the macros in priority order
        current_node = node
        for macro in applicable_macros:
            result = macro.apply(current_node)
            if result is not None:
                # If the macro returned something, use it as the new node
                current_node = result
                # If a macro returns a list, we should return it immediately
                if isinstance(current_node, list):
                    return current_node
                    
        # Return the final transformed node if it's different from the original
        if current_node is not node:
            return current_node
            
        return None
    
    def generate_unique_var_name(self, prefix: str = "nodes_auto") -> str:
        """Generate a unique variable name."""
        self.var_counter += 1
        return f"{prefix}_{self.var_counter}"
    
    def create_assignment_and_qqb(self, func_call_node: ast.Call, var_name: str = None) -> List[ast.AST]:
        """
        Create assignment and QUASI_QUOTE_BLOCK call for a function call.
        
        This is a helper method for common extension macro patterns.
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
        
        # Fix missing locations
        ast.fix_missing_locations(assignment)
        ast.fix_missing_locations(qqb_call)
        
        return [assignment, qqb_call]