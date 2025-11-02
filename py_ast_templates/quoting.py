import ast
from typing import List, Any, Dict, Union
from .hygiene import gensym # Import gensym

class AST_ACCUMULATOR_BLOCK:
    """
    Context manager to define the scope for procedural AST generation.
    Code within this block is executed as Python logic, but only collects
    the sequence of AST nodes emitted by QUASI_QUOTE_BLOCK calls.
    Static code is discarded.
    """
    def __init__(self, accumulator=None):
        self.accumulator = [] if accumulator is None else accumulator

    def __enter__(self):
        return self.accumulator

    def __exit__(self, exc_type, exc_val, exc_tb):
        # The accumulator is available via the instance variable
        pass

# The QUASI_QUOTE_BLOCK function is the explicit command to emit AST nodes
# into the accumulator. Its action depends on its argument type.
def _evaluate_ast_node(node: ast.AST, _exec_globals: Dict[str, Any]) -> Any:
    # This function is used for evaluating AST nodes that are *not* intended
    # to be treated as AST literals, but rather as Python expressions
    # that yield values (e.g., in pre-accumulator assignments).
    # NOTE: This function is designed for evaluating simple AST expressions (literals, names, calls, attributes, lists).
    # It does not support complex Python expressions like binary operations, unary operations, if expressions, etc.
    # Due to its recursive nature, deeply nested AST structures could lead to a RecursionError.
    if isinstance(node, ast.Constant):
        return node.value
    elif isinstance(node, ast.Name):
        if node.id in _exec_globals:
            return _exec_globals[node.id]
        else:
            raise NameError(f"Name '{node.id}' not found in macro execution context during AST evaluation.")
    elif isinstance(node, ast.List):
        return [_evaluate_ast_node(el, _exec_globals) for el in node.elts]
    elif isinstance(node, ast.Attribute):
        value = _evaluate_ast_node(node.value, _exec_globals)
        if hasattr(value, node.attr):
            return getattr(value, node.attr)
        else:
            raise AttributeError(f"'{value}' has no attribute '{node.attr}'")
    elif isinstance(node, ast.Call):
        # Special handling for gensym calls
        if isinstance(node.func, ast.Name) and node.func.id == 'gensym':
            # Evaluate arguments to gensym
            args = [_evaluate_ast_node(arg, _exec_globals) for arg in node.args]
            keywords = {kw.arg: _evaluate_ast_node(kw.value, _exec_globals) for kw in node.keywords}
            return gensym(*args, **keywords)

        func = _evaluate_ast_node(node.func, _exec_globals)
        args = [_evaluate_ast_node(arg, _exec_globals) for arg in node.args]
        keywords = {kw.arg: _evaluate_ast_node(kw.value, _exec_globals) for kw in node.keywords}
        if callable(func):
            return func(*args, **keywords)
        else:
            raise TypeError(f"'{func}' is not callable during AST evaluation of a Call node.")
    return node

def _handle_function_call_arg(arg_node: ast.Call, _accumulator: List[ast.AST]):
    """
    Handles an ast.Call node passed as an argument to QUASI_QUOTE_BLOCK.
    It appends the Call node directly to the accumulator.
    """
    _accumulator.append(arg_node)

def _handle_list_arg(arg_node: Union[ast.List, List[ast.AST]], _accumulator: List[ast.AST], exec_globals=None):
    """
    Handles an ast.List node or a Python list of AST nodes.
    Expects elements to be AST nodes directly.
    """
    list_elements = []
    if isinstance(arg_node, ast.List):
        # If it's an AST List, its elements are already AST nodes.
        list_elements = arg_node.elts
    elif isinstance(arg_node, list):
        # If it's a Python list, ensure its elements are AST nodes.
        list_elements = arg_node

    # Handle serialized AST nodes (for quasi_quote_literal)
    processed_elements = []
    for element in list_elements:
        # Check if the element is a Constant containing serialized AST nodes
        if isinstance(element, ast.Constant) and isinstance(element.value, bytes):
            try:
                import pickle
                deserialized_node = pickle.loads(element.value)
                if isinstance(deserialized_node, ast.AST):
                    processed_elements.append(deserialized_node)
                else:
                    processed_elements.append(element)  # Keep original if not AST
            except Exception:
                processed_elements.append(element)  # Keep original if deserialization fails
        # Check if the element is a bytes object (serialized AST node)
        elif isinstance(element, bytes):
            try:
                import pickle
                deserialized_node = pickle.loads(element)
                if isinstance(deserialized_node, ast.AST):
                    processed_elements.append(deserialized_node)
                else:
                    processed_elements.append(element)  # Keep original if not AST
            except Exception:
                processed_elements.append(element)  # Keep original if deserialization fails
        else:
            processed_elements.append(element)
    
    # If exec_globals is provided, transform the AST nodes to replace parameter references
    # NOTE: We've disabled this transformation to preserve variable reference semantics
    # Previously, this would replace variable references with their current values,
    # which breaks the expected behavior where generated code should reference variables
    # rather than inline their values.
    # 
    # For example, if a macro generates 'result = context_value', it should generate
    # that exact code, not 'result = None' (where None is the current value of context_value).
    # The variable reference should be preserved for execution time evaluation.
    if exec_globals:
        # Disabled: This transformation was causing incorrect behavior
        # class ParamReplaceTransformer(ast.NodeTransformer):
        #     def __init__(self, exec_globals):
        #         self.exec_globals = exec_globals
        #         
        #     def visit_Name(self, node):
        #         if isinstance(node.ctx, ast.Load) and node.id in self.exec_globals:
        #             # Replace with constant value if it's a simple type
        #             value = self.exec_globals[node.id]
        #             if isinstance(value, (int, float, str, bool, type(None))):
        #                 return ast.Constant(value=value)
        #             # For more complex objects, we could handle them differently if needed
        #             # For now, let's handle them the same way
        #             elif hasattr(value, '__dict__') or isinstance(value, (list, dict, tuple)):
        #                 # For complex types, we can't easily convert to AST constant
        #                 # So just leave the original node
        #                 pass
        #         return self.generic_visit(node)
        # 
        # for i, element in enumerate(processed_elements):
        #     if isinstance(element, ast.AST):
        #         transformer = ParamReplaceTransformer(exec_globals)
        #         processed_elements[i] = transformer.visit(element)
        pass  # Do nothing - preserve variable references in generated code
    
    for element in processed_elements:
        if not isinstance(element, ast.AST):
            raise ValueError(f"QUASI_QUOTE_BLOCK list argument must contain only AST nodes, got {type(element)}")
    
    _accumulator.extend(processed_elements)

def _handle_name_arg(arg_node: ast.Name, _accumulator: List[ast.AST]):
    """
    Handles an ast.Name node.
    Appends the Name node itself.
    """
    _accumulator.append(arg_node)

def _handle_ast_node_arg(arg_node: ast.AST, _accumulator: List[ast.AST]):
    """
    Handles a direct ast.AST node.
    """
    _accumulator.append(arg_node)

def QUASI_QUOTE_BLOCK(arg_node: Any, _accumulator: List[ast.AST], exec_globals=None):
    """
    The explicit command to emit AST nodes into the AST_ACCUMULATOR_BLOCK.
    This function is called during the execution of the macro's Python logic.
    It now expects `arg_node` to be an AST node (or a list of AST nodes) directly.
    """
    if isinstance(arg_node, ast.Call):
        _handle_function_call_arg(arg_node, _accumulator)
    elif isinstance(arg_node, ast.List) or isinstance(arg_node, list):
        _handle_list_arg(arg_node, _accumulator, exec_globals)
    elif isinstance(arg_node, ast.Name):
        _handle_name_arg(arg_node, _accumulator)
    elif isinstance(arg_node, ast.AST): # Generic AST node
        _handle_ast_node_arg(arg_node, _accumulator)
    elif callable(arg_node): # Handle function objects for implicit AST capture
        try:
            import inspect
            import textwrap
            source_code = inspect.getsource(arg_node)
            # Dedent the source code to correctly parse it
            dedented_source_code = textwrap.dedent(source_code)
            # Parse the function's source code into an AST module
            func_ast = ast.parse(dedented_source_code)
            # The body of the function is a list of statements
            if isinstance(func_ast, ast.Module) and func_ast.body and isinstance(func_ast.body, (ast.FunctionDef, ast.AsyncFunctionDef)):
                _accumulator.extend(func_ast.body.body)
            else:
                raise RuntimeError(f"Could not extract function body AST from callable object {arg_node.__name__}. This might happen for nested functions or dynamically generated code. Consider using `quasi_quote_literal` as a fallback.")
        except (TypeError, OSError, RuntimeError) as e:
            raise RuntimeError(f"Failed to implicitly capture AST for function '{arg_node.__name__}': {e}. Consider using `quasi_quote_literal` as a fallback.") from e
    else:
        raise ValueError(f"QUASI_QUOTE_BLOCK argument must be an AST node (e.g., ast.Call, ast.List, ast.Name, or other ast.AST type), a list of AST nodes, or a callable function object, got {type(arg_node)}")

class quasi_quote_literal:
    def __init__(self, target_var_name: str = None):
        self.target_var_name = target_var_name

    def __enter__(self):
        # This context manager is primarily for AST transformation.
        # At runtime, it doesn't need to do anything special.
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass