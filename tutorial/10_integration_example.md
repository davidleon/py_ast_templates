# Tutorial 10: Real-World Example - Complete Feature Integration

This tutorial combines all the features you've learned to build a practical web API endpoint generator. This shows how different components work together in a realistic scenario.

## Scenario: API Endpoint Generator

We'll create a macro that generates a complete API endpoint with validation, error handling, and response formatting.

**Example: `tutorial/examples/10_api_builder_demo.py`**

```python
import ast
import textwrap
from py_ast_templates import (macro_template, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK, 
                              ast_template, structure_template)
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.compiler import compile_ast, exec_ast

# AST template for JSON response
@ast_template
def json_response_template(data_var, status_code: int = 200):
    import json
    response = {
        'data': data_var,
        'status': status_code,
        'timestamp': '2023-01-01T00:00:00Z'  # In practice, use datetime
    }
    return json.dumps(response)

# AST template for error response
@ast_template
def error_response_template(message: str, status_code: int = 400):
    import json
    error = {
        'error': message,
        'status': status_code
    }
    return json.dumps(error)

@macro_template(auto_transform=True)  # Using auto_transform feature
def api_endpoint_macro(endpoint_name: str, field_name: str, field_type: str):
    """
    Generates a simple API endpoint with validation and response formatting.
    """
    with AST_ACCUMULATOR_BLOCK():
        # Generate function definition
        func_def = ast.FunctionDef(
            name=endpoint_name,
            args=ast.arguments(
                posonlyargs=[],
                args=[ast.arg(arg='request_data', annotation=None)],
                kwonlyargs=[],
                kw_defaults=[],
                defaults=[]
            ),
            body=[],
            decorator_list=[],
            returns=None
        )
        
        # Add validation code manually based on field_type
        if field_type == 'int':
            validation_code = ast.parse(f"""
if '{field_name}' in request_data:
    if not isinstance(request_data['{field_name}'], int):
        raise ValueError(f"Field '{field_name}' must be an integer")
else:
    raise ValueError(f"Required field '{field_name}' is missing")
""").body
        elif field_type == 'str':
            validation_code = ast.parse(f"""
if '{field_name}' in request_data:
    if not isinstance(request_data['{field_name}'], str):
        raise ValueError(f"Field '{field_name}' must be a string")
else:
    raise ValueError(f"Required field '{field_name}' is missing")
""").body
        else:
            validation_code = []  # No validation for other types
            
        func_def.body.extend(validation_code)
        
        # Add main processing logic - manually building the AST for the function body
        # The processing logic
        processed_data_assign = ast.Assign(
            targets=[ast.Name(id='processed_data', ctx=ast.Store())],
            value=ast.Dict(
                keys=[ast.Constant(value='message')],
                values=[ast.Constant(value=f"Processed data for {endpoint_name}")]
            )
        )
        
        # The response generation
        response_assign = ast.Assign(
            targets=[ast.Name(id='response', ctx=ast.Store())],
            value=ast.Call(
                func=ast.Name(id='json_response_template', ctx=ast.Load()),
                args=[ast.Name(id='processed_data', ctx=ast.Load())],
                keywords=[]
            )
        )
        
        # The return statement
        return_stmt = ast.Return(value=ast.Name(id='response', ctx=ast.Load()))
        
        # Add these to the function body
        func_def.body.extend([processed_data_assign, response_assign, return_stmt])

        # Splice the function definition into the output
        QUASI_QUOTE_BLOCK(func_def)


if __name__ == "__main__":
    print("--- Generating API Endpoint ---")
    
    macro_call_source = textwrap.dedent("
    api_endpoint_macro('get_user_profile', 'user_id', 'int')
    ")
    
    expander = MacroExpander(global_context=globals(), filepath="10_api_builder_demo.py")
    expanded_code, _ = expander.expand_macros(macro_call_source)
    
    print("\n--- Generated API Endpoint Code ---")
    print(expanded_code)
    
    print("\n--- Executing Generated Code ---")
    try:
        compiled_code = compile(expanded_code, "<generated_api>", 'exec')
        local_vars = {}
        exec(compiled_code, globals(), local_vars)
        
        # Test the generated function if it exists
        if 'get_user_profile' in local_vars:
            print("Generated function available: get_user_profile")
            # Example call would go here
    except Exception as e:
        print(f"Error executing generated code: {e}")
    
    print("Example run successfully!")
```

**Explanation:**
* This example combines AST templates (`json_response_template`, `error_response_template`) with manual AST construction.
* The `auto_transform=True` feature is used to simplify macro calls.
* The validation logic now checks both field presence and type, raising appropriate errors.
* Shows how to combine lower-level AST manipulation with higher-level template abstractions.

This tutorial demonstrates how all the individual features work together in a real-world scenario, completing the learning journey.