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
    """
    Evaluates an AST node by executing it in the provided execution context.
    This function is used for evaluating AST nodes that are *not* intended
    to be treated as AST literals, but rather as Python expressions
    that yield values (e.g., in pre-accumulator assignments).
    """
    # Add a safety check to ensure we're working with an AST node
    if not isinstance(node, ast.AST):
        # If it's not an AST node, return as-is
        # This handles cases where the function is called on non-AST objects
        return node
    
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

def _handle_list_arg(arg_node: Union[ast.List, List[Any]], _accumulator: List[ast.AST], exec_globals=None):
    """
    Handles an ast.List node or a Python list of AST nodes.
    Expects elements to be AST nodes, lists of AST nodes, or serialized AST nodes (bytes).
    """
    list_elements = []
    if isinstance(arg_node, ast.List):
        list_elements = arg_node.elts
    elif isinstance(arg_node, list):
        list_elements = arg_node
    else:
        # This case should ideally not be reached if arg_node is always ast.List or list
        # but as a safeguard, if it's a single AST node, append it.
        # This might happen if a non-list AST node is passed to _handle_list_arg by mistake.
        if isinstance(arg_node, ast.AST):
            _accumulator.append(arg_node)
            return
        raise ValueError(f"Internal error: _handle_list_arg received unexpected type {type(arg_node)}")

    for element in list_elements:
        if isinstance(element, list):
            # Recursively handle nested lists
            _handle_list_arg(element, _accumulator, exec_globals)
        elif isinstance(element, ast.Constant) and isinstance(element.value, bytes):
            # Handle serialized AST nodes wrapped in ast.Constant
            try:
                import pickle
                deserialized_node = pickle.loads(element.value)
                if isinstance(deserialized_node, ast.AST):
                    _accumulator.append(deserialized_node)
                else:
                    raise ValueError(f"Deserialized object from bytes in ast.Constant is not an AST node: {type(deserialized_node)}")
            except Exception as e:
                raise ValueError(f"Failed to deserialize AST node from ast.Constant bytes: {e}") from e
        elif isinstance(element, bytes):
            # Handle raw serialized AST nodes (bytes)
            try:
                import pickle
                deserialized_node = pickle.loads(element)
                if isinstance(deserialized_node, ast.AST):
                    _accumulator.append(deserialized_node)
                else:
                    raise ValueError(f"Deserialized object from bytes is not an AST node: {type(deserialized_node)}")
            except Exception as e:
                raise ValueError(f"Failed to deserialize AST node from bytes: {e}") from e
        elif isinstance(element, ast.AST):
            # Handle direct AST nodes
            _accumulator.append(element)
        elif hasattr(element, 'astnodes') and hasattr(element, '__iter__'):
            # Handle ManipulableASTNodes object
            for manipulable_node in element.astnodes:
                if not isinstance(manipulable_node, ast.AST):
                    raise ValueError(f"ManipulableASTNodes contains non-AST objects: {type(manipulable_node)}")
                _accumulator.append(manipulable_node)
        else:
            raise ValueError(f"QUASI_QUOTE_BLOCK list argument must contain only AST nodes, lists of AST nodes, or serialized AST nodes (bytes), got {type(element)}.")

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

def _handle_callable_arg(arg_node: Any, _accumulator: List[ast.AST], exec_globals=None):
    """
    Handles a callable function object passed to QUASI_QUOTE_BLOCK for implicit AST capture.
    """
    try:
        import inspect
        import textwrap
        source_code = inspect.getsource(arg_node)
        # Dedent the source code to correctly parse it
        dedented_source_code = textwrap.dedent(source_code)
        # Parse the function's source code into an AST module
        func_ast = ast.parse(dedented_source_code)
        # The body of the function is a list of statements
        # Check if the first element of the body is a function definition
        if isinstance(func_ast, ast.Module) and func_ast.body and isinstance(func_ast.body[0], (ast.FunctionDef, ast.AsyncFunctionDef)):
            _accumulator.extend(func_ast.body[0].body)
        else:
            raise RuntimeError(f"Could not extract function body AST from callable object {arg_node.__name__}. This might happen for nested functions or dynamically generated code. Consider using `quasi_quote_literal` as a fallback.")
    except (TypeError, OSError, RuntimeError) as e:
        raise RuntimeError(f"Failed to implicitly capture AST for function '{arg_node.__name__}': {e}. Consider using `quasi_quote_literal` as a fallback.") from e

def QUASI_QUOTE_BLOCK(arg_node: Any, _accumulator: List[ast.AST], exec_globals=None, _source_line: int = None):
    """
    The explicit command to emit AST nodes into the AST_ACCUMULATOR_BLOCK.
    This function is called during the execution of the macro's Python logic.
    It now supports AST nodes, lists of AST nodes, callable functions, and string literals.
    
    Args:
        arg_node: The argument to be processed. Can be:
            - An ast.AST node
            - A list of ast.AST nodes
            - A callable function object (for implicit AST capture)
            - A string containing valid Python code (will be parsed to AST)
        _accumulator: The list to append generated AST nodes to.
        exec_globals: The globals dictionary for execution context (optional).
        _source_line: The line number in the macro definition where this call originated (optional).
    """
    start_index = len(_accumulator)

    if isinstance(arg_node, str):
        # Handle string literals by parsing them into AST nodes
        # This allows QUASI_QUOTE_BLOCK("print('hello')") syntax
        try:
            import textwrap
            # Dedent the string to handle multi-line strings with indentation
            dedented_str = textwrap.dedent(arg_node)
            parsed_ast = ast.parse(dedented_str)
            # Add each statement in the parsed module to the accumulator
            for node in parsed_ast.body:
                if _source_line is not None:
                    for child in ast.walk(node):
                        setattr(child, '_template_source_line', _source_line)
                _accumulator.append(node)
        except SyntaxError as e:
            raise SyntaxError(f"Invalid Python code in QUASI_QUOTE_BLOCK string: {e}")
            
    elif isinstance(arg_node, ast.AST):
        # Handle single AST node
        _handle_ast_node_arg(arg_node, _accumulator)
        
    elif isinstance(arg_node, (list, ast.List)):
        # Handle list of AST nodes
        _handle_list_arg(arg_node, _accumulator, exec_globals)
        
    elif callable(arg_node):
        # Handle callable (implicit capture)
        _handle_callable_arg(arg_node, _accumulator, exec_globals)
        
    elif hasattr(arg_node, 'astnodes'):
         # Handle ManipulableASTNodes object
        for node in arg_node.astnodes:
             _accumulator.append(node)
             
    else:
        # Check if it's a list of non-AST objects (e.g. strings) which is not supported directly
        if isinstance(arg_node, list) and len(arg_node) > 0 and not isinstance(arg_node[0], ast.AST):
            raise ValueError(f"QUASI_QUOTE_BLOCK received a list containing non-AST objects. "
                           f"Each element must be an AST node, got {type(arg_node[0])} in the list. "
                           f"If you're trying to emit multiple functions, call QUASI_QUOTE_BLOCK for each one individually.")
        
        raise ValueError(f"QUASI_QUOTE_BLOCK argument must be an AST node (e.g., ast.Call, ast.List, ast.Name, or other ast.AST type), "
                       f"a list of AST nodes, a callable (function), or a string. Got {type(arg_node)}.")



class ManipulableASTNodes:
    """Enhanced AST nodes container with intuitive manipulation methods."""
    
    def __init__(self, nodes):
        # Convert serialized nodes to actual AST nodes if needed
        processed_nodes = []
        import pickle
        for node in nodes:
            if isinstance(node, bytes):  # Serialized node
                processed_nodes.append(pickle.loads(node))
            else:
                processed_nodes.append(node)
        
        self.astnodes = processed_nodes
        self._nodes = self.astnodes  # Alternative access for consistency
    
    def rename_function(self, new_name):
        """Rename the first function found in the captured nodes."""
        for node in self.astnodes:
            if isinstance(node, ast.FunctionDef):
                node.name = new_name
                break
        return self
    
    def rename_function_at_index(self, index, new_name):
        """Rename a function at a specific index."""
        if index < len(self.astnodes) and isinstance(self.astnodes[index], ast.FunctionDef):
            self.astnodes[index].name = new_name
        return self
    
    def replace_parameter(self, old_param, new_param):
        """Replace a parameter name in all functions."""
        for node in self.astnodes:
            if isinstance(node, ast.FunctionDef):
                for arg in node.args.args:
                    if arg.arg == old_param:
                        arg.arg = new_param
        return self
    
    def replace_constant_values(self, replacements):
        """Replace constant values and names in all nodes."""
        class Replacer(ast.NodeTransformer):
            def visit_Constant(self, node):
                if isinstance(node.value, str):
                    new_value = node.value
                    for old_val, new_val in replacements.items():
                        new_value = new_value.replace(str(old_val), str(new_val))
                    if new_value != node.value:
                        return ast.Constant(value=new_value)
                elif node.value in replacements:
                    return ast.Constant(value=replacements[node.value])
                return self.generic_visit(node)
            
            def visit_JoinedStr(self, node):
                # Handle f-strings
                new_values = []
                changed = False
                for value in node.values:
                    if isinstance(value, ast.FormattedValue) and isinstance(value.value, ast.Constant):
                        # Check if the constant value needs replacement
                        const_node = value.value
                        if isinstance(const_node.value, str):
                            new_str = const_node.value
                            for old_val, new_val in replacements.items():
                                new_str = new_str.replace(str(old_val), str(new_val))
                            if new_str != const_node.value:
                                new_const = ast.Constant(value=new_str)
                                new_values.append(ast.FormattedValue(
                                    value=new_const,
                                    conversion=value.conversion,
                                    format_spec=value.format_spec
                                ))
                                changed = True
                                continue
                    new_values.append(value)
                
                if changed:
                    return ast.JoinedStr(values=new_values)
                return self.generic_visit(node)
            
            def visit_Name(self, node):
                # Handle name nodes (identifiers) - replace if they match replacement keys
                if node.id in replacements and isinstance(node.ctx, ast.Load):
                    # Replace with a constant if the replacement value is a number/string
                    replacement_val = replacements[node.id]
                    try:
                        # Try to convert to int
                        converted = int(replacement_val)
                        return ast.Constant(value=converted)
                    except ValueError:
                        try:
                            # Try to convert to float
                            converted = float(replacement_val)
                            return ast.Constant(value=converted)
                        except ValueError:
                            # Keep as a string
                            return ast.Constant(value=replacement_val)
                return self.generic_visit(node)
        
        replacer = Replacer()
        for i, node in enumerate(self.astnodes):
            self.astnodes[i] = replacer.visit(node)
        return self
    
    def add_parameter(self, func_index, param_name, annotation=None):
        """Add a parameter to a function at specific index."""
        if func_index < len(self.astnodes) and isinstance(self.astnodes[func_index], ast.FunctionDef):
            new_arg = ast.arg(arg=param_name, annotation=annotation)
            self.astnodes[func_index].args.args.append(new_arg)
        return self
    
    def set_docstring(self, func_index, docstring):
        """Set docstring for function at specific index."""
        if func_index < len(self.astnodes) and isinstance(self.astnodes[func_index], ast.FunctionDef):
            func_node = self.astnodes[func_index]
            # Check if first statement is a docstring
            if (func_node.body and 
                isinstance(func_node.body[0], ast.Expr) and
                isinstance(func_node.body[0].value, ast.Constant) and
                isinstance(func_node.body[0].value.value, str)):
                func_node.body[0].value.value = docstring
            else:
                # Insert new docstring at the beginning
                docstring_node = ast.Expr(value=ast.Constant(value=docstring))
                func_node.body.insert(0, docstring_node)
        return self
    
    def filter_by_type(self, node_type):
        """Filter nodes by type."""
        return [node for node in self.astnodes if isinstance(node, node_type)]
    
    def first_function(self):
        """Get the first function node."""
        for node in self.astnodes:
            if isinstance(node, ast.FunctionDef):
                return node
        return None
    
    def first(self, node_type=None):
        """Get the first node, optionally filtered by type."""
        if node_type:
            for node in self.astnodes:
                if isinstance(node, node_type):
                    return node
        elif self.astnodes:
            return self.astnodes[0]
        return None
    
    def __getitem__(self, index):
        """Allow indexing access."""
        return self.astnodes[index] if index < len(self.astnodes) else None
    
    def __len__(self):
        """Allow len() call."""
        return len(self.astnodes)
    
    def __iter__(self):
        """Allow iteration."""
        return iter(self.astnodes)
    
    def __getattr__(self, name):
        """
        Delegate unknown methods to the underlying astnodes list.
        This allows the object to be used in contexts where a list is expected.
        """
        if hasattr(self.astnodes, name):
            return getattr(self.astnodes, name)
        raise AttributeError(f"'{self.__class__.__name__}' object has no attribute '{name}'")
    
    def __eq__(self, other):
        """Allow comparison with lists of AST nodes."""
        if isinstance(other, list):
            return self.astnodes == other
        if hasattr(other, 'astnodes'):
            return self.astnodes == other.astnodes
        return False


class quasi_quote_literal:
    def __init__(self, target_var_name: str = None):
        self.target_var_name = target_var_name
        self._captured_nodes = None

    def __enter__(self):
        # This context manager is primarily for AST transformation.
        # At runtime, it doesn't need to do anything special.
        # Store a reference to self for validation purposes
        import sys
        frame = sys._getframe(1)
        self._caller_frame = frame
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        # Check if we're being used correctly by seeing if the captured nodes were used
        # This is a simple heuristic - in a real implementation we'd track usage better
        pass