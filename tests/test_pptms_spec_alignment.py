import ast
import pytest
from py_ast_templates.macro_system import MacroExpander, macro_template, gensym, UniqueName, AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK
from py_ast_templates.registry import create_isolated_registry

# Create a module-level registry for this test file
test_registry = create_isolated_registry("test_pptms_spec_alignment")

def create_test_expander(template_func, global_context=None, local_context=None, filepath="<string>"):
    """Create a MacroExpander with the module-level registry containing the given template."""
    # Register the template in the module-level registry if not already registered
    template_name = f"{template_func.__module__}.{template_func.__name__}"
    if template_name not in test_registry.templates:
        test_registry.register_template(template_name, template_func)
    
    # Create and return the expander with the module-level registry
    return MacroExpander(
        global_context=global_context, 
        local_context=local_context, 
        filepath=filepath, 
        macro_registry=test_registry
    )

@pytest.fixture(autouse=True)
def reset_registry():
    """Reset the module template registry before each test to ensure isolation."""
    # Store the original templates
    original_templates = test_registry.backup()
    yield
    # Restore the original templates after each test
    test_registry.restore(original_templates)

def test_hygienic_exception_handling():
    """
    Tests the Use Case 1: Hygienic Variable Injection.
    This macro should generate a try...except block with a uniquely named
    exception variable.
    """
    @macro_template
    def safe_execute(try_body_ast): # try_body_ast will be the AST node(s) for the try block
        e_var = gensym("e")
        with AST_ACCUMULATOR_BLOCK():
            # Construct the AST for the try...except block
            # The try_body_ast should be a list of statements
            try_block_ast = ast.Try(
                body=try_body_ast if isinstance(try_body_ast, list) else [try_body_ast],
                handlers=[
                    ast.ExceptHandler(
                        type=ast.Name(id='Exception', ctx=ast.Load()),
                        name=e_var.id,  # Use the string ID directly, not a Name node
                        body=[
                            ast.Expr(value=ast.Call(
                                func=ast.Name(id='print', ctx=ast.Load()),
                                args=[ast.BinOp(
                                    left=ast.Constant(value="Caught exception: "),
                                    op=ast.Add(),
                                    right=ast.Call(
                                        func=ast.Name(id='str', ctx=ast.Load()),
                                        args=[ast.Name(id=e_var.id, ctx=ast.Load())],
                                        keywords=[]
                                    )
                                )],
                                keywords=[]
                            ))
                        ]
                    )
                ],
                orelse=[],
                finalbody=[]
            )
            QUASI_QUOTE_BLOCK(try_block_ast)

    # User code should call the macro with a simple expression
    # We need to create the AST for the body to be passed to the macro
    user_code = """safe_execute(
[ast.Expr(value=ast.Call(
    func=ast.Name(id='print', ctx=ast.Load()),
    args=[ast.Constant(value="Attempting operation...")],
    keywords=[]
))]
)"""
    
    # Create a context that includes ast module for the macro to work with
    context = {'ast': ast, 'safe_execute': safe_execute}
    
    expander = create_test_expander(safe_execute, global_context=context, filepath=__file__)
    expanded_code, _ = expander.expand_macros(user_code, context, {})
    print("--- Expanded Code ---")
    print(expanded_code)
    print("---------------------")

    compiled_ast = ast.parse(expanded_code)
    try_node_found = False
    for node in ast.walk(compiled_ast):
        if isinstance(node, ast.Try):
            try_node_found = True
            assert len(node.handlers) == 1
            except_handler = node.handlers[0]
            assert except_handler.name is not None
            # The exception variable name is now a string directly
            exception_var_name = except_handler.name
            assert exception_var_name.startswith("__e_")
            break
    assert try_node_found, "Expanded code does not contain a Try node"
    print("Test passed: Hygienic exception handling macro works as specified.")

def test_dynamic_structure_generation():
    """
    Tests the Use Case 2: Dynamic Structure Generation.
    A macro that chooses between two code blocks based on a condition.
    """
    @macro_template
    def conditional_block(condition: bool):
        print(f"DEBUG: Macro conditional_block received condition: {condition}")
        with AST_ACCUMULATOR_BLOCK():
                                            if condition:
                                                print_expr = ast.Expr(value=ast.Call(
                                                    func=ast.Name(id='print', ctx=ast.Load()),
                                                    args=[ast.Constant(value="Condition was true")],
                                                    keywords=[]
                                                ))
                                                QUASI_QUOTE_BLOCK(print_expr)
                                            else:
                                                print_expr = ast.Expr(value=ast.Call(
                                                    func=ast.Name(id='print', ctx=ast.Load()),
                                                    args=[ast.Constant(value="Condition was false")],
                                                    keywords=[]
                                                ))
                                                QUASI_QUOTE_BLOCK(print_expr)

    user_code_true = "conditional_block(True)"
    user_code_false = "conditional_block(False)"

    # Create a combined context that includes both global and local macros
    combined_context = globals().copy()
    combined_context.update(locals())
    
    expander = create_test_expander(conditional_block, global_context=combined_context, local_context=locals(), filepath=__file__)

    expanded_true, _ = expander.expand_macros(user_code_true, combined_context, locals())
    expanded_false, _ = expander.expand_macros(user_code_false, combined_context, locals())

    ast_true = ast.parse(expanded_true)
    ast_false = ast.parse(expanded_false)

    print(f"DEBUG: ast_true dump: {ast.dump(ast_true)}")
    print(f"DEBUG: ast_false dump: {ast.dump(ast_false)}")

    print_node_true = None
    for node in ast.walk(ast_true):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'print':
            print_node_true = node
            break
    assert print_node_true is not None
    assert isinstance(print_node_true.args, list)
    assert len(print_node_true.args) == 1
    assert isinstance(print_node_true.args[0], ast.Constant)
    assert print_node_true.args[0].value == "Condition was true"     
    print_node_false = None
    for node in ast.walk(ast_false):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'print':
            print_node_false = node
            break
    assert print_node_false is not None
    assert isinstance(print_node_false.args[0], ast.Constant)    
    assert print_node_false.args[0].value == "Condition was false"
    
    print("Test passed: Dynamic structure generation works as specified.")

if __name__ == "__main__":
    print("Running PPTMS Specification Alignment Tests...")
    test_hygienic_exception_handling()
    test_dynamic_structure_generation()
    print("All tests passed.")
