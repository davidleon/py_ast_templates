
import ast
import inspect
import textwrap
from py_ast_templates.registry import macro_template
from py_ast_templates.quoting import AST_ACCUMULATOR_BLOCK
from py_ast_templates.macro_system import MacroExpander

def test_context_availability_debug():
    @macro_template
    def debug_context_test():
        with AST_ACCUMULATOR_BLOCK():
            pass

    # Manually trigger the logic that fails
    expander = MacroExpander(filepath="tests/repro_debug_failure.py")
    
    # Get the macro function definition
    macro_func = debug_context_test
    source_code = inspect.getsource(macro_func)
    dedented_source = textwrap.dedent(source_code)
    func_ast = ast.parse(dedented_source).body[0]
    
    # Call _process_pre_accumulator_assignments
    exec_globals = {}
    try:
        expander._process_pre_accumulator_assignments(func_ast, [], exec_globals, "debug_context_test")
        print("Success!")
    except Exception as e:
        print(f"Failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_context_availability_debug()
