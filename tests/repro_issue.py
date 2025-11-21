
from py_ast_templates import macro_template, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK, ast_template, structure_template
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast
import ast
import textwrap

# --- Test Case 1: Direct ast_template usage ---
@ast_template
def simple_print(msg):
    print(msg)

@macro_template
def macro_using_ast_template(name: str):
    with AST_ACCUMULATOR_BLOCK():
        QUASI_QUOTE_BLOCK(simple_print(f"Direct: {name}"))

# --- Test Case 2: structure_template usage ---
@structure_template
def make_print_stmt(msg):
    return simple_print(msg)

@macro_template
def macro_using_structure_template(name: str):
    with AST_ACCUMULATOR_BLOCK():
        QUASI_QUOTE_BLOCK(make_print_stmt(f"Structure: {name}"))

# --- Test Case 3: Nested ast_template usage ---
@macro_template
def macro_using_nested_ast_template(name: str):
    @ast_template
    def nested_print(msg):
        print(msg)
    with AST_ACCUMULATOR_BLOCK():
        QUASI_QUOTE_BLOCK(nested_print(f"Nested: {name}"))

def run_test(macro_call_code, test_name):
    print(f"\n--- Running {test_name} ---")
    expander = MacroExpander(filepath="tests/repro_issue.py")
    try:
        # Pass globals() to allow macros to see top-level definitions (Test 1 & 2)
        expanded_code, _ = expander.expand_macros(textwrap.dedent(macro_call_code), global_context=globals())
        print("Expansion successful.")
        module_ast = ast.parse(expanded_code)
        compiled = compile_ast(module_ast)
        exec_ast(compiled, globals(), locals())
    except Exception as e:
        print(f"FAILED: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    run_test('macro_using_ast_template("Test1")', "Test Case 1 (Direct ast_template)")
    run_test('macro_using_structure_template("Test2")', "Test Case 2 (structure_template)")
    run_test('macro_using_nested_ast_template("Test3")', "Test Case 3 (Nested ast_template)")
