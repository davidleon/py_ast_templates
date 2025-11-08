import pytest
import ast
import textwrap
import sys
import io
from contextlib import redirect_stderr

from py_ast_templates.macro_system import macro_template_class, MacroExpander, AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK
from py_ast_templates.registry import template_registry
from py_ast_templates.core import structure_template, source_preserving_decorator
from py_ast_templates.compiler import compile_ast, exec_ast
from py_ast_templates.exception_interpreter import install_exception_hook, uninstall_exception_hook

# Define a simple class-based macro that generates an error
# Define a structure template for the error AST
@source_preserving_decorator
@structure_template
def _error_ast_structure():
    # The content here is what would be emitted
    QUASI_QUOTE_BLOCK([
        ast.Pass(), # Added to prevent the code from being treated as a docstring
        ast.Expr(value=ast.BinOp(
            left=ast.Constant(value=1),
            op=ast.Div(),
            right=ast.Constant(value=0) # This will cause a ZeroDivisionError
        ))
    ])

# Define a simple class-based macro that generates an error
@macro_template_class
class ErrorMacro:
    def __init__(self, value: int):
        self.value = value

    def __call__(self) -> None: # Changed return type to None as it emits via accumulator
        with AST_ACCUMULATOR_BLOCK():
            # Call the structure template to get the AST nodes
            nodes = _error_ast_structure()
            # Emit the nodes into the accumulator
            QUASI_QUOTE_BLOCK(nodes)

def test_exception_interpretation_subprocess(tmp_path):
    import json # For json.dumps
    import subprocess # For subprocess.run
    import os # Explicitly import os here to fix NameError

    source_code = textwrap.dedent("""
        import math
        
        # Line 3: Macro call starts here
        ErrorMacro(10) 
        # Line 5: Another statement
        x = 1 + 2
    """)

    # Create MacroExpander instance
    expander = MacroExpander(filepath="test_source.py")

    # Expand the macro - pass the ErrorMacro and _error_ast_structure in the global context
    expanded_code, source_map_data = expander.expand_macros(source_code, {'ErrorMacro': ErrorMacro, '_error_ast_structure': _error_ast_structure}, {})
    #expanded_code = "pass\n" + expanded_code  # Removed to prevent docstring issue
    print("\n--- Expanded Code ---" + expanded_code)
    print("\n--- Source Map Data ---" + str(source_map_data))

    # Create a temporary script to run in a subprocess
    temp_script_path = tmp_path / "temp_script.py"
    
    expanded_code_json = json.dumps(expanded_code)
    # Convert MacroDebugInfo to JSON serializable format
    source_map_data_json = json.dumps(source_map_data.to_json_serializable())
    
    # The content of the temporary script
    script_content = textwrap.dedent(f'''
import sys
import os
import ast
import json

from py_ast_templates.compiler import compile_ast, exec_ast
from py_ast_templates.exception_interpreter import install_exception_hook, uninstall_exception_hook

expanded_code = {expanded_code_json}
source_map_data = {source_map_data_json}

print("SUBPROCESS DEBUG: Before installing exception hook.", file=sys.stderr)
install_exception_hook(source_map_data, expanded_code)
print("SUBPROCESS DEBUG: After installing exception hook.", file=sys.stderr)

compiled_ast = ast.parse(expanded_code, filename="<macro_generated_code>")
compiled_code_obj = compile_ast(compiled_ast, filename="<macro_generated_code>")
print("SUBPROCESS DEBUG: Before exec_ast.", file=sys.stderr)
import dis # Added for debugging
print("SUBPROCESS DEBUG: Compiled code object:", compiled_code_obj, file=sys.stderr)
dis.dis(compiled_code_obj, file=sys.stderr) # Added for debugging
exec_ast(compiled_code_obj, {{}}, {{}})
print("SUBPROCESS DEBUG: After exec_ast (should not reach here).", file=sys.stderr)
uninstall_exception_hook()
print("SUBPROCESS DEBUG: Exception hook uninstalled.", file=sys.stderr)    ''')
    temp_script_path.write_text(script_content)
    env = os.environ.copy()
    env["TEST_PROJECT_ROOT"] = os.getcwd() # Pass current working directory as env var

    result = subprocess.run(
        [sys.executable, str(temp_script_path)],
        capture_output=True,
        text=True,
        check=False, # Don't raise CalledProcessError for non-zero exit codes
        env=env # Pass the modified environment
    )

    output = result.stderr
    print("\n--- Captured Traceback from Subprocess ---\n" + output)

    # Assertions
    assert "ZeroDivisionError: division by zero" in output
    assert "File \"test_source.py\", line 5, in <macro_call> (expanded from macro 'ErrorMacro')" in output
    assert "1 / 0" in output
