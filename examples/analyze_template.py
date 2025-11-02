# py_ast_templates/examples/analyze_template.py
import ast
from typing import TypeVar, Generic, Callable, Optional
from py_ast_templates.core import macro_template, Placeholder

T = TypeVar('T')

@macro_template
def analyze_computation_template(
    R: Placeholder[object],
    window: Placeholder[int] = 10,  # Expects an integer, default 10
    analysis_method: Placeholder[str] = "slope" # Expects a string, default "slope"
) -> ast.AsyncFunctionDef:
    """
    Template for an @analyze-like macro transformation.
    This function's AST defines the structure of the generated code.
    """
    async def _generated_analysis_function():
        history_metric = await R.P_Gen_History
        # Dynamically call the method based on analysis_method
        return getattr(history_metric, f"get_{analysis_method}")(window=window)
    return _generated_analysis_function
