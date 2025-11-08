"""
Easy AST Template System - A decorator that converts normal Python code directly to AST nodes.
"""
import ast
import inspect
import textwrap
from typing import Callable, List, Any


class EasyASTTemplate:
    """
    An enhanced AST template that allows direct calling with normal Python code
    that gets converted to AST nodes automatically.
    """
    def __init__(self, func_ast: ast.FunctionDef, param_names: list):
        self.func_ast = func_ast
        self.param_names = param_names
        # Store the original body for template instantiation
        self.template_body = [node for node in func_ast.body]
        
    def apply(self, **kwargs) -> list:
        """
        Apply the template with the given parameter values and return the resulting AST nodes.
        """
        # Create a transformer to replace parameter references with actual values
        class ParamReplacer(ast.NodeTransformer):
            def __init__(self, param_values):
                self.param_values = param_values
                
            def visit_Name(self, node):
                if isinstance(node.ctx, ast.Load) and node.id in self.param_values:
                    # Replace with the actual value
                    value = self.param_values[node.id]
                    if isinstance(value, ast.AST):
                        # If it's already an AST node, return it directly
                        return value
                    elif hasattr(value, '__class__') and value.__class__.__name__ == 'UniqueName':
                        # Handle gensym symbols - replace with their id
                        return ast.Name(id=value.id, ctx=node.ctx)
                    else:
                        # Convert the value to an AST node
                        return self.literal_quote(value)
                return self.generic_visit(node)
                
            def visit_Assign(self, node):
                # Handle special case for dynamic variable names on left side
                new_targets = []
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id in self.param_values:
                        # This is a special case where the variable name itself is a parameter
                        value = self.param_values[target.id]
                        if isinstance(value, str):
                            # Replace with a new Name node with the string value
                            new_target = ast.Name(id=value, ctx=target.ctx)
                            ast.copy_location(new_target, target)
                            new_targets.append(new_target)
                        elif hasattr(value, '__class__') and value.__class__.__name__ == 'UniqueName':
                            # Handle gensym symbols - replace with their id
                            new_target = ast.Name(id=value.id, ctx=target.ctx)
                            ast.copy_location(new_target, target)
                            new_targets.append(new_target)
                        else:
                            new_targets.append(target)
                    else:
                        new_targets.append(target)
                node.targets = new_targets
                return self.generic_visit(node)
                
            def literal_quote(self, obj: Any) -> ast.AST:
                """
                Converts a Python object into its equivalent AST representation.
                This is the reverse of ast.literal_eval.
                """
                if obj is None:
                    return ast.Constant(value=None)
                elif isinstance(obj, bool):
                    return ast.Constant(value=obj)
                elif isinstance(obj, (int, float, str)):
                    return ast.Constant(value=obj)
                elif isinstance(obj, list):
                    return ast.List(elts=[self.literal_quote(item) for item in obj], ctx=ast.Load())
                elif isinstance(obj, tuple):
                    return ast.Tuple(elts=[self.literal_quote(item) for item in obj], ctx=ast.Load())
                elif isinstance(obj, set):
                    return ast.Set(elts=[self.literal_quote(item) for item in obj])
                elif isinstance(obj, dict):
                    keys = [self.literal_quote(key) for key in obj.keys()]
                    values = [self.literal_quote(value) for value in obj.values()]
                    return ast.Dict(keys=keys, values=values)
                else:
                    raise TypeError(f"Unsupported type for literal_quote: {type(obj)}")

        # Create a copy of the template body
        import copy
        body_copy = copy.deepcopy(self.template_body)
        
        # Apply parameter replacement
        replacer = ParamReplacer(kwargs)
        transformed_body = [replacer.visit(node) for node in body_copy]
        
        # Fix missing locations
        for node in transformed_body:
            ast.fix_missing_locations(node)
            
        return transformed_body

    def __call__(self, *args, **kwargs):
        """
        Allow the template to be called directly with arguments.
        This enables the usage pattern you requested.
        """
        # Map positional arguments to parameter names
        if len(args) > len(self.param_names):
            raise TypeError(f"Too many positional arguments. Expected at most {len(self.param_names)}, got {len(args)}")
        
        # Create kwargs from positional args
        call_kwargs = {}
        for i, arg in enumerate(args):
            call_kwargs[self.param_names[i]] = arg
            
        # Add keyword arguments
        call_kwargs.update(kwargs)
        
        # Apply the template
        return self.apply(**call_kwargs)


def easy_ast_template(func: Callable) -> EasyASTTemplate:
    """
    Decorator that captures a function's body as an AST template and allows
    for automatic transformation of function calls to AST nodes.
    
    The decorated function can be called directly to generate AST nodes,
    eliminating the need for manual AST construction.
    
    Example:
        @easy_ast_template
        def generate_query(table, columns=None):
            '''Write normal Python code that becomes AST nodes.'''
            if columns is None:
                query = f"SELECT * FROM {table}"
            else:
                query = f"SELECT {', '.join(columns)} FROM {table}"
            print(query)
            
        # Usage becomes trivial:
        ast_nodes = generate_query("users", ["id", "name"])
    """
    try:
        source = inspect.getsource(func)
        func_ast_list = ast.parse(textwrap.dedent(source)).body
        func_ast = func_ast_list[0]
        # Store the original source and function for later reference
        func_ast._original_source = source
        func_ast._original_func = func
    except (TypeError, OSError) as e:
        # If we can't get the source now, try to use stored source if available
        if hasattr(func, '_original_source'):
            source = func._original_source
            func_ast_list = ast.parse(textwrap.dedent(source)).body
            func_ast = func_ast_list[0]
        else:
            # For easy_ast_template, we really need the source code to capture the function body
            # If we can't get it, this is a critical error
            raise ValueError(f"Cannot get source for {func.__name__}: {e}. Source code is required for easy_ast_template.")

    if not isinstance(func_ast, (ast.FunctionDef, ast.AsyncFunctionDef)):
        raise ValueError("easy_ast_template can only decorate functions.")

    # Extract parameter names
    param_names = [arg.arg for arg in func_ast.args.args]
    
    # Create and return EasyASTTemplate instance
    return EasyASTTemplate(func_ast, param_names)