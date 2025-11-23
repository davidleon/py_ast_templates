import ast
import textwrap
from py_ast_templates import macro_template, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.capture_code import capture_code_block
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast

# Define the functions whose bodies will be captured
# These functions are NOT decorated with @capture_code_block here
# Instead, we will use capture_code_block on their source later.

def _my_logic_body(data_source: str):
    print(f"Fetching data from: {data_source}")
    raw_data = [1, 2, 3] # Simulate data fetching
    processed_data = [x * 2 for x in raw_data]
    return processed_data

async def _my_async_logic_body(url: str):
    print(f"Making async request to: {url}")
    response = "async_response" # Simulate async operation
    return response

@macro_template
def advanced_capture_macro(source: str, api_url: str):
    """
    Macro demonstrating the use of capture_code_block.
    """
    with AST_ACCUMULATOR_BLOCK():
        # Use capture_code_block to get the AST body of _my_logic_body
        captured_logic_body = capture_code_block(_my_logic_body)
        
        # Manually construct the function definition for my_captured_logic
        my_captured_logic_func_def = ast.FunctionDef(
            name='my_captured_logic',
            args=ast.arguments(
                posonlyargs=[],
                args=[ast.arg(arg='data_source', annotation=ast.Name(id='str', ctx=ast.Load()))],
                vararg=None,
                kwonlyargs=[],
                kw_defaults=[],
                kwarg=None,
                defaults=[]
            ),
            body=captured_logic_body, # Use the captured body
            decorator_list=[],
            returns=None
        )
        QUASI_QUOTE_BLOCK(my_captured_logic_func_def)

        # Use capture_code_block to get the AST body of _my_async_logic_body
        captured_async_logic_body = capture_code_block(_my_async_logic_body)

        # Manually construct the function definition for my_async_captured_logic
        my_async_captured_logic_func_def = ast.AsyncFunctionDef( # Use AsyncFunctionDef
            name='my_async_captured_logic',
            args=ast.arguments(
                posonlyargs=[],
                args=[ast.arg(arg='url', annotation=ast.Name(id='str', ctx=ast.Load()))],
                vararg=None,
                kwonlyargs=[],
                kw_defaults=[],
                kwarg=None,
                defaults=[]
            ),
            body=captured_async_logic_body, # Use the captured body
            decorator_list=[],
            returns=None
        )
        QUASI_QUOTE_BLOCK(my_async_captured_logic_func_def)

        # Now, call the generated functions for demonstration
        QUASI_QUOTE_BLOCK(f"result_sync = my_captured_logic('{source}')")
        QUASI_QUOTE_BLOCK("print(f'Sync result: {result_sync}')")
        
        # For async function, we'll show that it creates a coroutine object
        # In a real async context, you would await this
        QUASI_QUOTE_BLOCK(f"result_async = my_async_captured_logic('{api_url}')")
        QUASI_QUOTE_BLOCK("print(f'Async result: {result_async}')")
        
        # Demonstrate how you'd use it in an async context
        QUASI_QUOTE_BLOCK(ast.parse("""
async def run_async_demo():
    result = await my_async_captured_logic('https://api.example.com/data')
    print(f'Async result (awaited): {result}')

# Note: To actually run the async function, you'd need to await it or use asyncio.run()
# For demonstration, we're showing the coroutine object that gets created
""").body)


if __name__ == "__main__":
    print("--- Expanding 'advanced_capture_macro' ---")
    
    macro_call_source = textwrap.dedent("""
    advanced_capture_macro("file.csv", "https://api.example.com/data")
    """ )
    
    expander = MacroExpander(global_context=globals(), filepath="08_capture_code_block_demo.py")
    expanded_code, _ = expander.expand_macros(macro_call_source)
    
    print("\n--- Generated AST ---")
    generated_ast = ast.parse(expanded_code)
    print(ast.dump(generated_ast, indent=4))

    print("\n--- Executing Generated Code ---")
    compiled_code = compile_ast(generated_ast)
    exec_ast(compiled_code, globals(), locals())
    print("Example run successfully!")