# py_ast_templates/examples/demo.py
import ast
import inspect
from py_ast_templates.core import TemplateRegistry
from py_ast_templates.transformer import TemplateASTTransformer
from py_ast_templates.compiler import compile_ast, exec_ast
from py_ast_templates.examples.analyze_template import analyze_computation_template

# 1. Ensure the template is registered (done by the decorator on import)
print(f"Template '{analyze_computation_template.__name__}' registered.")

# Mock R object for execution
class MockHistoryMetric:
    def get_slope(self, window):
        return f"Slope calculated with window={window}"
    def get_mean(self, window):
        return f"Mean calculated with window={window}"

class MockR:
    @property
    def P_Gen_History(self):
        # This property returns a coroutine object directly
        async def _awaitable_history():
            print("Awaiting R.P_Gen_History...")
            return MockHistoryMetric()
        return _awaitable_history() # Call the async function to get the coroutine object


# 2. Define user arguments for the macro call
user_macro_args = {
    'R': MockR(),
    'window': 20,
    'analysis_method': 'mean',
    'history_metric':MockHistoryMetric()
}

# 3. Create the transformer
transformer = TemplateASTTransformer(
    template_name=analyze_computation_template.__name__,
    user_args=user_macro_args
)

# 4. Transform the AST
transformed_ast = transformer.transform()

# Print the transformed AST (for inspection)
print("\n--- Transformed AST ---")
print(ast.dump(transformed_ast, indent=4))

# 5. Compile the transformed AST
compiled_code = compile_ast(transformed_ast)

# 6. Execute the compiled code (in a dummy environment)
print("\n--- Executing Generated Code ---")
dummy_globals = {}
dummy_locals = {}

dummy_globals['R'] = MockR()
dummy_globals['getattr'] = getattr # Ensure getattr is available in the execution scope

exec_ast(compiled_code, dummy_globals, dummy_locals)

# The transformed function should now be in dummy_locals
generated_func = dummy_locals['_generated_analysis_function']
if generated_func:
    print(f"Generated function found: {generated_func.__name__}")
    # Simulate calling the generated async function
    import asyncio
    async def run_generated():
        result = await generated_func()
        print(f"Result from generated function: {result}")
    
    asyncio.run(run_generated())

# 7. Inspect Source Map (for debugging)
print("\n--- Source Map ---")
for entry in transformer.source_map._entries:
    print(f"Generated: L{entry.generated_line} C{entry.generated_col} -> Template: {entry.template_name} L{entry.template_line} C{entry.template_col}")
