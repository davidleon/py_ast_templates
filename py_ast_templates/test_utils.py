import ast
import textwrap
import inspect
import re
from typing import List, Any, Tuple, Optional

def create_test_macro_template(name: str, body: str) -> ast.FunctionDef:
    """
    Helper function to create a test macro template AST node.
    
    Args:
        name: The name of the function
        body: The body of the function as a string (will be parsed)
        
    Returns:
        An ast.FunctionDef node representing the macro template
    """
    # Create a simple function template
    func_code = f"""
def {name}():
    with AST_ACCUMULATOR_BLOCK():
        {body}
"""
    
    # Parse and extract the function definition
    module = ast.parse(textwrap.dedent(func_code))
    return module.body[0]

def create_test_placeholder_arg(name: str, type_annotation: str = "Any") -> ast.arg:
    """
    Helper function to create a test placeholder argument.
    
    Args:
        name: The name of the argument
        type_annotation: The type annotation (default: "Any")
        
    Returns:
        An ast.arg node representing the placeholder argument
    """
    # Create the type annotation
    if type_annotation == "Any":
        annotation = ast.Name(id="Any", ctx=ast.Load())
    else:
        # For more complex annotations, we'd need to parse them
        annotation = ast.Name(id=type_annotation, ctx=ast.Load())
    
    return ast.arg(arg=name, annotation=annotation)

def get_accumulated_nodes(macro_expander_instance) -> List[ast.AST]:
    """
    Helper function to get the accumulated nodes from a macro expander.
    
    Args:
        macro_expander_instance: The MacroExpander instance
        
    Returns:
        List of accumulated AST nodes
    """
    # This is a simplified version - in practice, you might need to access
    # the accumulator through different means depending on the implementation
    if hasattr(macro_expander_instance, 'current_macro_accumulator'):
        return list(macro_expander_instance.current_macro_accumulator)
    return []


def find_error_line_in_template(template_func) -> Tuple[Optional[int], Optional[str]]:
    """
    Finds the line number of the error-causing line in a template function.
    The error-causing line is identified by a comment containing '# expected exception'
    at the end of the same line as the code.
    
    Args:
        template_func: The template function to analyze
        
    Returns:
        A tuple containing:
        - The absolute line number of the error-causing line in the template source
        - The actual code line that causes the error (without comment)
    """
    # Handle structure template functions specially since they're transformed
    # and source code retrieval may fail
    if hasattr(template_func, '_is_structure_template_wrapper'):
        # For structure templates, we need to get the source differently
        try:
            # Get the module object from the function's module name
            import importlib
            module = importlib.import_module(template_func.__module__)
            module_source = inspect.getsource(module)
            module_lines = module_source.splitlines()
            
            # Find the function in the module source by name
            func_name = template_func.__name__
            found_func = False
            func_start_line = -1
            func_end_line = -1
            
            for i, line in enumerate(module_lines):
                if f"def {func_name}(" in line and not found_func:
                    found_func = True
                    func_start_line = i + 1  # Convert to 1-based line numbers
                    # Find the end of the function by looking for the next function or class
                    for j in range(i + 1, len(module_lines)):
                        # Look for next function definition, class or decorator that's not @structure_template
                        if (module_lines[j].startswith('def ') or 
                            module_lines[j].startswith('class ') or 
                            (module_lines[j].startswith('@') and not module_lines[j].strip().startswith('@structure_template'))):
                            func_end_line = j
                            break
                    if func_end_line == -1:  # If no end found, go to end of file
                        func_end_line = len(module_lines)
                    break
            
            if found_func:
                func_lines = module_lines[func_start_line - 1:func_end_line]
                # For structure templates, return the first line that contains ast.Div()
                # as a reasonable approximation of where the error might occur
                for i, line in enumerate(func_lines):
                    if 'ast.Div()' in line:
                        actual_code = line.strip()
                        absolute_line = func_start_line + i
                        return (absolute_line, actual_code)
                
                # If no ast.Div() found, return the first line of the function body
                if len(func_lines) > 1:
                    actual_code = func_lines[1].strip()  # First line after function definition
                    absolute_line = func_start_line + 1
                    return (absolute_line, actual_code)
        except Exception:
            pass
    
    # For regular templates, get the source code as before
    try:
        source_lines, start_line = inspect.getsourcelines(template_func)
        
        for i, line in enumerate(source_lines):
            if '# expected exception' in line:
                # Extract the actual code part (remove the comment)
                code_match = re.search(r'^(\s*[^\s#]+[^\n]*)', line)
                if code_match:
                    actual_code = code_match.group(1).strip()
                    absolute_line = start_line + i
                    return (absolute_line, actual_code)
    except (OSError, TypeError):
        pass
    
    # If nothing found, return None
    return (None, None)