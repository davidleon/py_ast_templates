# py_ast_templates/core.py
import ast
import inspect
import textwrap
import uuid
from collections.abc import Callable
from typing import Any, Generic, TypeVar, Dict, Union

# Import the shared quasi_quote utility
from .quasi_quote_utils import handle_quasi_quote_literal

T = TypeVar('T')

class Placeholder(Generic[T]):
    """A type hint to mark arguments in a macro template function.

    That should be replaced by values from the user's macro call.
    """
    pass

def source_preserving_decorator(func: Callable) -> Callable:
    """
    A decorator that preserves the source code and line number of the original function.
    This should be applied to functions that will later be used with AST template decorators
    to ensure their source code is available even in environments where inspect.getsource() fails.
    """
    try:
        # Get and store the source code and line number at decoration time
        source = inspect.getsource(func)
        func._original_source = source
        func._original_func = func
        # Also get the starting line number if possible
        try:
            _, start_line = inspect.getsourcelines(func)
            func._original_start_line = start_line
        except (OSError, TypeError):
            # If we can't get the line numbers, that's okay - just store the source
            func._original_start_line = None
    except (TypeError, OSError):
        # If we can't get source now, that's okay - we'll try again later
        pass
    
    return func

def literal_quote(obj: Any) -> ast.AST:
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
        return ast.List(elts=[literal_quote(item) for item in obj], ctx=ast.Load())
    elif isinstance(obj, tuple):
        return ast.Tuple(elts=[literal_quote(item) for item in obj], ctx=ast.Load())
    elif isinstance(obj, set):
        return ast.Set(elts=[literal_quote(item) for item in obj])
    elif isinstance(obj, dict):
        keys = [literal_quote(key) for key in obj.keys()]
        values = [literal_quote(value) for value in obj.values()]
        return ast.Dict(keys=keys, values=values)
    else:
        raise TypeError(f"Unsupported type for literal_quote: {type(obj)}")


class ASTTemplate:
    """
    Represents a captured AST template that can be instantiated with specific values.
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
                        return literal_quote(value)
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


def ast_template(func: Callable) -> ASTTemplate:
    """
    Decorator that captures a function's body as an AST template.
    
    The decorated function is not executed but instead its AST is captured
    and can be applied with specific values using the apply method or direct call.
    
    Example:
        @ast_template
        def print_template(message):
            print(message)
            
        # Apply the template with specific values (both ways work)
        ast_nodes = print_template.apply(message="Hello, World!")
        ast_nodes = print_template("Hello, World!")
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
            # For ast_template, we really need the source code to capture the function body
            # If we can't get it, this is a critical error
            raise ValueError(f"Cannot get source for {func.__name__}: {e}. Source code is required for ast_template.")

    if not isinstance(func_ast, ast.FunctionDef | ast.AsyncFunctionDef):
        raise ValueError("ast_template can only decorate functions.")

    # Extract parameter names
    param_names = [arg.arg for arg in func_ast.args.args]
    
    # Create and return ASTTemplate instance
    return ASTTemplate(func_ast, param_names)

    if not isinstance(func_ast, ast.FunctionDef | ast.AsyncFunctionDef):
        raise ValueError("ast_template can only decorate functions.")

    # Extract parameter names
    param_names = [arg.arg for arg in func_ast.args.args]
    
    # Create and return ASTTemplate instance
    return ASTTemplate(func_ast, param_names)

def _pptms_qqb_internal_call(arg_node: ast.AST, accumulator: list[ast.AST], exec_locals: dict[str, Any]):
    """Internal helper for structure_template to pass AST nodes directly to QUASI_QUOTE_BLOCK."""
    # When called from a structure template, we need to find QUASI_QUOTE_BLOCK in the proper scope
    # First try to get it from the locals passed in
    qqb_func = exec_locals.get('QUASI_QUOTE_BLOCK')
    
    # If not found in locals, try to get it from globals
    if not qqb_func:
        # Get globals from the frame where this was called
        import inspect
        frame = inspect.currentframe()
        try:
            # Go up one frame to the structure template caller
            caller_frame = frame.f_back
            if caller_frame:
                qqb_func = caller_frame.f_globals.get('QUASI_QUOTE_BLOCK')
        finally:
            del frame  # Avoid reference cycles
    
    # If still not found, try to get it from builtins (last resort)
    if not qqb_func:
        import builtins
        qqb_func = getattr(builtins, 'QUASI_QUOTE_BLOCK', None)
    
    if qqb_func:
        # Pass all arguments to the MacroExpander's injected QUASI_QUOTE_BLOCK
        # We also need to pass the globals/locals for proper context
        import inspect
        frame = inspect.currentframe()
        try:
            caller_frame = frame.f_back
            if caller_frame:
                exec_globals = caller_frame.f_globals
                qqb_func(arg_node, accumulator, exec_globals)
            else:
                # Fallback if we can't get the caller frame
                qqb_func(arg_node, accumulator, exec_locals)
        finally:
            del frame
    else:
        raise RuntimeError("QUASI_QUOTE_BLOCK not found in the execution environment of _pptms_qqb_internal_call.")


def structure_template(func: Callable) -> Callable:
    """
    Decorator that transforms a function into a composable, AST-generating template.

    It rewrites the function's AST to intercept QUASI_QUOTE_BLOCK calls,
    accumulate their AST nodes, and return them as a list.
    This decorator is idempotent.
    """
    # Idempotency check: If the function has been transformed, return it as is.
    if getattr(func, '_is_transformed_by_structure_template', False):
        return func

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
            # For structure_template, we really need the source code to transform the function
            # If we can't get it, this is a critical error
            raise ValueError(f"Cannot get source for {func.__name__}: {e}. Source code is required for structure_template.")

    if not isinstance(func_ast, ast.FunctionDef | ast.AsyncFunctionDef):
        raise ValueError(f"structure_template can only decorate functions.")

    accumulator_name = f"__accumulator_{uuid.uuid4().hex[:8]}__"

    class QQBTransformer(ast.NodeTransformer):
        def visit_Expr(self, node: ast.Expr) -> Any:
            if not (isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name) and node.value.func.id == 'QUASI_QUOTE_BLOCK'):
                return self.generic_visit(node)

            if len(node.value.args) != 1:
                raise ValueError("QUASI_QUOTE_BLOCK expects exactly one argument.")
            
            arg_node = node.value.args[0]
            
            # 1. Create the Call function name: _pptms_qqb_internal_call
            func_name = ast.Name(id='_pptms_qqb_internal_call', ctx=ast.Load())
            # Copy location from the original statement (node)
            ast.copy_location(func_name, node) 
            
            # 2. Create the accumulator name for the Call's arguments
            acc_name_arg = ast.Name(id=accumulator_name, ctx=ast.Load())
            ast.copy_location(acc_name_arg, node)
            
            # 3. Create the Call to locals() to get the actual locals dictionary
            locals_call_arg = ast.Call(func=ast.Name(id='locals', ctx=ast.Load()), args=[], keywords=[])
            ast.copy_location(locals_call_arg, node)

            # 4. Create the Call node
            new_call = ast.Call(
                func=func_name,
                # arg_node (the original QQB argument) already has location
                args=[arg_node, acc_name_arg, locals_call_arg],
                keywords=[]
            )
            ast.copy_location(new_call, node)

            # 5. Wrap the Call in an Expr statement
            new_expr = ast.Expr(value=new_call)
            # Copy location from original node to the new top-level statement
            ast.copy_location(new_expr, node) 
            
            return new_expr

        def visit_With(self, node: ast.With) -> Any:
            # Check for QUASI_QUOTE_BLOCK
            is_qqb = False
            if node.items:
                context_expr = node.items[0].context_expr
                if isinstance(context_expr, (ast.Call, ast.Name)) and 'QUASI_QUOTE_BLOCK' in ast.dump(context_expr):
                    is_qqb = True

            if is_qqb:
                # This is a 'with QUASI_QUOTE_BLOCK():' statement.
                # We need to transform its body into a call to _pptms_qqb_internal_call
                # with the body as the arg_node.
                
                # The body needs to be visited first to apply any nested transformations.
                transformed_body = [self.visit(stmt) for stmt in node.body]
                
                # Serialize the transformed body nodes so they can be passed as expressions
                import pickle
                serialized_nodes = []
                for stmt in transformed_body:
                    serialized_node = pickle.dumps(stmt)
                    const_node = ast.Constant(value=serialized_node)
                    ast.copy_location(const_node, stmt)
                    serialized_nodes.append(const_node)
                
                # Create a list of the serialized nodes
                list_node = ast.List(elts=serialized_nodes, ctx=ast.Load())
                ast.copy_location(list_node, node)
                
                # Now, create the call to _pptms_qqb_internal_call
                func_name = ast.Name(id='_pptms_qqb_internal_call', ctx=ast.Load())
                ast.copy_location(func_name, node)
                
                acc_name_arg = ast.Name(id=accumulator_name, ctx=ast.Load())
                ast.copy_location(acc_name_arg, node)
                
                locals_call_arg = ast.Call(func=ast.Name(id='locals', ctx=ast.Load()), args=[], keywords=[])
                ast.copy_location(locals_call_arg, node)

                new_call = ast.Call(
                    func=func_name,
                    args=[list_node, acc_name_arg, locals_call_arg],
                    keywords=[]
                )
                ast.copy_location(new_call, node)
                
                new_expr = ast.Expr(value=new_call)
                ast.copy_location(new_expr, node) 
                
                return new_expr

            # Handle CAPTURE_CODE context manager in structure templates
            for item in node.items:
                if isinstance(item.context_expr, ast.Call) and isinstance(item.context_expr.func, ast.Name) and item.context_expr.func.id == 'CAPTURE_CODE':
                    # Check for auto_capture=True keyword argument
                    auto_capture = False
                    for keyword in item.context_expr.keywords:
                        if keyword.arg == 'auto_capture' and isinstance(keyword.value, ast.Constant) and keyword.value.value is True:
                            auto_capture = True
                            break
                    
                    if auto_capture:
                        # Transform the with block to automatically emit nodes via QUASI_QUOTE_BLOCK
                        result_nodes = []
                        import pickle
                        for body_node in node.body:
                            # Serialize the body node
                            serialized_node = pickle.dumps(body_node)
                            const_node = ast.Constant(value=serialized_node)
                            ast.copy_location(const_node, body_node)

                            # Create a call to QUASI_QUOTE_BLOCK with the serialized node
                            qqb_call = ast.Call(
                                func=ast.Name(id='QUASI_QUOTE_BLOCK', ctx=ast.Load()),
                                args=[const_node],
                                keywords=[]
                            )
                            ast.copy_location(qqb_call, node)
                            ast.fix_missing_locations(qqb_call)
                            
                            # Wrap in an Expr node since this is a statement
                            expr_node = ast.Expr(value=qqb_call)
                            ast.copy_location(expr_node, node)
                            ast.fix_missing_locations(expr_node)
                            
                            result_nodes.append(expr_node)
                        # Return a list of statements (not expressions)
                        return result_nodes
                elif isinstance(item.context_expr, ast.Call) and isinstance(item.context_expr.func, ast.Name) and item.context_expr.func.id == 'quasi_quote_literal':
                    # Handle quasi_quote_literal context manager using shared utility
                    assign_node = handle_quasi_quote_literal(node, item)
                    # Return the assignment node directly (it's already a statement)
                    return assign_node
                elif isinstance(item.context_expr, ast.Name) and item.context_expr.id == 'quasi_quote_literal':
                    # Handle direct Name reference: with quasi_quote_literal as target:
                    assign_node = handle_quasi_quote_literal(node, item)
                    # Return the assignment node directly (it's already a statement)
                    return assign_node
            
            return self.generic_visit(node)

    transformer = QQBTransformer()
    new_body = []
    for stmt in func_ast.body:
        result = transformer.visit(stmt)
        if isinstance(result, list):
            new_body.extend(result)
        else:
            new_body.append(result)
    
    init_node = ast.Assign(targets=[ast.Name(id=accumulator_name, ctx=ast.Store())], value=ast.List(elts=[], ctx=ast.Load()))
    ast.copy_location(init_node, func_ast) # Copy location from func_ast

    return_node = ast.Return(value=ast.Name(id=accumulator_name, ctx=ast.Load()))
    ast.copy_location(return_node, func_ast) # Copy location from func_ast
    
    func_ast.body = [init_node] + new_body + [return_node]
    
    # Remove the original decorator to prevent recursion
    func_ast.decorator_list = []

    new_module_ast = ast.Module(body=[func_ast], type_ignores=[])
    ast.fix_missing_locations(new_module_ast)
    
    exec_globals = func.__globals__.copy()  # Make a copy to avoid modifying the original
    local_scope = {}
    # Inject the internal QQB call helper into the execution environment
    exec_globals['_pptms_qqb_internal_call'] = _pptms_qqb_internal_call
    exec(compile(new_module_ast, f'<transformed_{func.__name__}>', 'exec'), exec_globals, local_scope)
    
    new_func = local_scope[func.__name__]
    
    # Set the flag to prevent re-transformation
    setattr(new_func, '_is_transformed_by_structure_template', True)
    
    # Mark this function as a structure template wrapper so the MacroExpander can handle it specially
    setattr(new_func, '_is_structure_template_wrapper', True)
    
    # Store the original source code for registry purposes
    # Use the stored source if available, otherwise use the source we just retrieved
    if hasattr(func_ast, '_original_source'):
        setattr(new_func, '_original_source', func_ast._original_source)
        setattr(new_func, '_original_func', func_ast._original_func)
    else:
        setattr(new_func, '_original_source', source)
        setattr(new_func, '_original_func', func)
    setattr(new_func, '_original_func', func)
    
    return new_func


def easy_ast_template(func: Callable) -> 'EasyASTTemplate':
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
    # Import here to avoid circular imports
    from py_ast_templates.easy_ast import EasyASTTemplate, easy_ast_template as easy_ast_template_impl
    return easy_ast_template_impl(func)