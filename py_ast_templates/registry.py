import ast
import inspect
import textwrap
from typing import List, Any, Callable, Dict, Tuple, Type, get_origin, Optional, Union
import copy
import sys
import threading

from .core import Placeholder
from .meta import MetaMacroTransformer, meta_macro_registry


class TemplateMacroRegistry:
    """
    Registry to store parsed ASTs and metadata of macro template functions.
    """
    def __init__(self, name: str = "default"):
        self.templates: Dict[str, Dict[str, Any]] = {}
        self.name = name

    def register_template(self, name: str, func: Callable):
        """
        Parses the decorated function's AST and stores it along with metadata.
        """
        # Check if this is a transformed structure template
        if hasattr(func, '_original_source'):
            # Use the original source code for structure templates
            source_code = getattr(func, '_original_source')
            original_func = getattr(func, '_original_func')
        elif hasattr(func, '_is_transformed_by_structure_template') and hasattr(func, '_original_func'):
            # This is a structure template that couldn't get source, but we still have the original func
            original_func = getattr(func, '_original_func')
            try:
                source_code = inspect.getsource(original_func)
            except (TypeError, OSError) as e:
                # If we can't get the source from the original function either, this is a critical error
                raise ValueError(f"Cannot get source for {original_func.__name__} (structure template): {e}")
        else:
            # Use the normal source code for regular functions
            try:
                source_code = inspect.getsource(func)
                original_func = func
            except (TypeError, OSError) as e:
                # For all template functions, we need the source code
                raise ValueError(f"Cannot get source for {func.__name__}: {e}")
            
        dedented_source_code = textwrap.dedent(source_code)
        func_ast = ast.parse(dedented_source_code)
        try:
            absolute_def_lineno = inspect.getsourcelines(original_func)[1] # Correctly extract the line number
            absolute_def_filename = inspect.getsourcefile(original_func)  # Get the file where macro is defined
        except (TypeError, OSError) as e:
            # If we can't get the source lines, use a default value
            absolute_def_lineno = 0
            absolute_def_filename = None

        # The func_ast will contain a Module node, and its body will have the FunctionDef
        if not func_ast.body or not isinstance(func_ast.body[0], (ast.FunctionDef, ast.AsyncFunctionDef)):
            raise ValueError(f"Macro template '{func.__name__}' must be a function definition. Found type: {type(func_ast.body[0])}, content: {ast.dump(func_ast.body[0])}")

        template_func_node = func_ast.body[0]

        # Extract argument metadata using inspect.signature for robustness
        args_metadata = {}
        signature = inspect.signature(original_func)
        for param_name, param in signature.parameters.items():
            arg_type = None
            if param.annotation is not inspect.Parameter.empty:
                # Attempt to resolve the type hint
                if hasattr(param.annotation, '__origin__') and param.annotation.__origin__ is Placeholder:
                    arg_type = param.annotation.__args__[0] # Get the type inside Placeholder[T]
                else:
                    arg_type = param.annotation
            
            default_value = None
            if param.default is not inspect.Parameter.empty:
                default_value = param.default

            args_metadata[param_name] = {
                'type': arg_type,
                'default': default_value,
                'is_placeholder': (hasattr(param.annotation, '__origin__') and param.annotation.__origin__ is Placeholder)
            }

        # Check for meta-macro transformation metadata
        # Get auto_transform from metadata if present
        func_metadata = getattr(func, '_macro_metadata', {})
        auto_transform = func_metadata.get('auto_transform', False) if func_metadata else False
        macro_metadata = {
            'auto_transform': auto_transform,
            'func_name': func.__name__,
            'module_name': func.__module__,
            'source_code': source_code,
            'signature': signature,
            'args_metadata': args_metadata
        }

        # Apply meta-macro transformations to the AST before storing
        if auto_transform or hasattr(func, '_apply_meta_transforms'):
            transformer = MetaMacroTransformer(meta_macro_registry)
            # Pass the current registry to the meta-macro so it can check templates
            macro_metadata['_current_registry'] = self
            transformed_func_node = transformer.transform_macro_ast(template_func_node, macro_metadata)
        else:
            transformed_func_node = template_func_node

        # Register with both full name and simple name for easier lookup
        full_name = name
        simple_name = func.__name__
        
        template_info = {
            'func': func, # Store the original callable function
            'func_ast': transformed_func_node,  # Use transformed AST if transformations were applied
            'original_func_ast': template_func_node,  # Keep original for reference
            'args_metadata': args_metadata,
            'return_type': signature.return_annotation if signature.return_annotation is not inspect.Parameter.empty else None,
            'source_code': source_code,
            'absolute_def_lineno': absolute_def_lineno,
            'absolute_def_filename': absolute_def_filename,  # Store the file path where macro is defined
            'simple_name': simple_name,
            'metadata': macro_metadata
        }
        
        self.templates[full_name] = template_info
        # Also register with simple name if not already taken
        if simple_name not in self.templates:
            self.templates[simple_name] = template_info
        # print(f"Registered template '{full_name}' with args_metadata: {args_metadata}") # Debugging

    def get_template(self, name: str) -> Dict[str, Any]:
        template = self.templates.get(name)
        if not template:
            # Provide helpful error message with available templates
            available_templates = [f"  - {key}" for key in self.templates.keys() if not key.startswith('_')]
            if available_templates:
                available_list = "\n".join(available_templates[:10])  # Show first 10
                if len(available_templates) > 10:
                    available_list += f"\n  ... and {len(available_templates) - 10} more"
                raise ValueError(f"Macro template '{name}' not found in TemplateMacroRegistry '{self.name}'.\nAvailable templates:\n{available_list}")
            else:
                raise ValueError(f"Macro template '{name}' not found in TemplateMacroRegistry '{self.name}'. No templates registered.")
        return template

    def get_template_by_simple_name(self, simple_name: str) -> Dict[str, Any]:
        """Get template by simple name (function name without module path)."""
        template = self.templates.get(simple_name)
        if not template:
            raise ValueError(f"Macro template with simple name '{simple_name}' not found in TemplateMacroRegistry '{self.name}'.")
        return template

    def register_class_template(self, name: str, cls: Type):
        """
        Registers a class as an AST macro template.
        """
        simple_name = cls.__name__
        template_info = {
            'cls': cls,
            'is_class_template': True,
            'name': name,
            'simple_name': simple_name
        }
        
        self.templates[name] = template_info
        # Also register with simple name if not already taken
        if simple_name not in self.templates:
            self.templates[simple_name] = template_info

    def list_templates(self) -> List[str]:
        """List all registered template names."""
        return [name for name in self.templates.keys() if not name.startswith('_')]

    def clear(self):
        """Clear all registered templates."""
        self.templates.clear()
        
    def backup(self) -> Dict[str, Dict[str, Any]]:
        """Create a backup of current templates."""
        return copy.deepcopy(self.templates)
        
    def restore(self, backup: Dict[str, Dict[str, Any]]) -> None:
        """Restore templates from backup."""
        self.templates.clear()
        self.templates.update(backup)
        
    def __enter__(self):
        """Context manager entry - backup current state."""
        self._backup = self.backup()
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - restore previous state."""
        self.restore(self._backup)
        del self._backup


# Global registry instance for backward compatibility
template_registry = TemplateMacroRegistry("global")

# Thread-local storage for module registry discovery
_local = threading.local()

def get_current_module_registry() -> Optional[TemplateMacroRegistry]:
    """Get the current module registry from thread-local storage."""
    return getattr(_local, 'current_registry', None)

def set_current_module_registry(registry: TemplateMacroRegistry):
    """Set the current module registry in thread-local storage."""
    _local.current_registry = registry

def create_isolated_registry(name: str = "isolated") -> TemplateMacroRegistry:
    """
    Create a new isolated registry instance with no templates registered.
    Useful for testing or creating sandboxed macro environments.
    """
    return TemplateMacroRegistry(name)

def macro_template(func_or_registry: Union[Callable, TemplateMacroRegistry, None] = None, *, registry: Optional[TemplateMacroRegistry] = None, **metadata) -> Callable:
    """
    Decorator to mark a function as an AST macro template.
    Can be used with or without arguments.
    @macro_template
    @macro_template(registry=my_registry)
    @macro_template(auto_transform=True)  # Enable automatic transformation
    """
    def decorator(func: Callable) -> Callable:
        # Determine target registry in this order:
        # 1. Explicit registry parameter
        # 2. Current module registry (from registry_context)
        # 3. Global template registry (default)
        if registry is not None:
            target_registry = registry
        else:
            current_module_registry = get_current_module_registry()
            target_registry = current_module_registry if current_module_registry is not None else template_registry
            
        template_name = f"{func.__module__}.{func.__name__}" if func.__module__ != "__main__" else func.__name__
        
        # Store metadata on the function for meta-macro processing
        if metadata:
            setattr(func, '_macro_metadata', metadata)
            
        target_registry.register_template(template_name, func)
        return func

    if func_or_registry is None:
        # Called with no arguments, e.g., @macro_template
        return decorator
    elif isinstance(func_or_registry, TemplateMacroRegistry):
        # Called with arguments, e.g., @macro_template(registry=my_registry)
        # In this case, func_or_registry is actually the registry argument
        registry = func_or_registry
        return decorator
    elif callable(func_or_registry):
        # Called without arguments, e.g., @macro_template
        # func_or_registry is the function being decorated
        return decorator(func_or_registry)
    else:
        raise TypeError("Invalid argument to macro_template decorator.")


def macro_template_class(cls_or_registry: Union[Type, TemplateMacroRegistry, None] = None, *, registry: Optional[TemplateMacroRegistry] = None) -> Type:
    """
    Decorator to mark a class as an AST macro template.
    Can be used with or without arguments.
    @macro_template_class
    @macro_template_class(registry=my_registry)
    """
    def decorator(cls: Type) -> Type:
        target_registry = registry if registry is not None else template_registry
        template_name = f"{cls.__module__}.{cls.__name__}" if cls.__module__ != "__main__" else cls.__name__
        target_registry.register_class_template(template_name, cls)
        return cls

    if cls_or_registry is None:
        # Called with no arguments, e.g., @macro_template_class
        return decorator
    elif isinstance(cls_or_registry, TemplateMacroRegistry):
        # Called with arguments, e.g., @macro_template_class(registry=my_registry) 
        # In this case, cls_or_registry is actually the registry argument
        registry = cls_or_registry
        return decorator
    elif isinstance(cls_or_registry, type):
        # Called without arguments, e.g., @macro_template_class
        # cls_or_registry is the class being decorated
        return decorator(cls_or_registry)
    else:
        raise TypeError("Invalid argument to macro_template_class decorator.")

class registry_context:
    """
    Context manager for working with a specific registry.
    Automatically sets the current registry for the duration of the context.
    """
    def __init__(self, registry: TemplateMacroRegistry = None):
        self.registry = registry if registry is not None else create_isolated_registry()
        self.previous_registry = None

    def __enter__(self):
        self.previous_registry = get_current_module_registry()
        set_current_module_registry(self.registry)
        return self.registry

    def __exit__(self, exc_type, exc_val, exc_tb):
        set_current_module_registry(self.previous_registry)