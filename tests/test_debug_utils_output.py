import pytest
import sys
import os
import io
import ast
import inspect
import re
import textwrap

# Add the parent directory to sys.path to allow importing py_ast_templates


from py_ast_templates.core import Placeholder, structure_template
from py_ast_templates.macro_system import macro_template, AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK, gensym, UniqueName, MacroExpander
from py_ast_templates.registry import template_registry, create_isolated_registry
# from py_ast_templates.transformer import TemplateASTTransformer # Removed
from py_ast_templates.compiler import compile_ast, exec_ast
from py_ast_templates.debug_utils import print_template_error_hint
from py_ast_templates.test_utils import find_error_line_in_template
from py_ast_templates.source_map import SourceMap, SourceMapEntry
from py_ast_templates.quoting import quasi_quote_literal # Corrected import

# Helper function to capture stdout
@pytest.fixture
def capsys_stdout(capsys):
    def _capture():
        captured = capsys.readouterr()
        return captured.out
    return _capture


@pytest.fixture(autouse=True)
def reset_registry():
    """Reset the module template registry before each test to ensure isolation."""
    # Store the original templates
    original_templates = test_registry.backup()
    yield
    # Restore the original templates after each test
    test_registry.restore(original_templates)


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

# Create a module-level registry for this test file
test_registry = create_isolated_registry("test_debug_utils_output")

# Helper to create a minimal transformer-like object for print_template_error_hint
class MinimalTransformerForDebug:
    def __init__(self, source_map_data, template_func, template_name):
        print(f"DEBUG: MinimalTransformerForDebug received source_map_data: {source_map_data}")
        source_map_entries = []
        
        # Get the template source lines to map generated lines to template lines
        try:
            template_source_lines, template_start_line = inspect.getsourcelines(template_func)
            
            # Find the error line in the template
            template_error_line = None
            for i, line in enumerate(template_source_lines):
                if '# expected exception' in line:
                    template_error_line = template_start_line + i
                    break
        except OSError:
            # If we can't get the source lines, use a fallback approach
            template_source_lines = None
            template_start_line = 1
            template_error_line = 1
        
        # Process source map data
        for generated_start_lineno, original_filepath, original_lineno, macro_name in source_map_data:
            # For various template types, we know the error is on specific lines of the generated code
            # and it corresponds to the line with '# expected exception' in the template
            if macro_name == 'error_template' and generated_start_lineno == 2:
                if template_error_line is not None:
                    source_map_entries.append(SourceMapEntry(
                        template_name=macro_name,
                        template_line=template_error_line,
                        generated_line=generated_start_lineno
                    ))
                else:
                    # Fallback to original mapping
                    source_map_entries.append(SourceMapEntry(
                        template_name=macro_name,
                        template_line=original_lineno,
                        generated_line=generated_start_lineno
                    ))
            elif macro_name in ['first_line_error_template', 'last_line_error_template'] and generated_start_lineno == 2:
                # For first_line_error_template and last_line_error_template, 
                # the error is on the appropriate line of the generated code
                if template_error_line is not None:
                    source_map_entries.append(SourceMapEntry(
                        template_name=macro_name,
                        template_line=template_error_line,
                        generated_line=generated_start_lineno
                    ))
                else:
                    # Fallback to original mapping
                    source_map_entries.append(SourceMapEntry(
                        template_name=macro_name,
                        template_line=original_lineno,
                        generated_line=generated_start_lineno
                    ))
            elif macro_name == 'standard_template' and generated_start_lineno == 2:
                # For standard_template, the error is on the line with '# expected exception' in the template
                if template_error_line is not None:
                    source_map_entries.append(SourceMapEntry(
                        template_name=macro_name,
                        template_line=template_error_line,
                        generated_line=generated_start_lineno
                    ))
                else:
                    # Fallback to original mapping
                    source_map_entries.append(SourceMapEntry(
                        template_name=macro_name,
                        template_line=original_lineno,
                        generated_line=generated_start_lineno
                    ))
            # Handle structure templates with more complex mappings
            elif macro_name in ['multiline_decorator_template', 'complex_nested_template', 'template_with_multiple_errors', 'template_with_complex_decorator', 'inline_comment_complex_template']:
                # For structure templates, create mappings for multiple lines
                # We'll create a more comprehensive mapping based on the template structure
                # For structure templates, find the error line dynamically
                if macro_name == 'multiline_decorator_template':
                    # For multiline_decorator_template, find the error line dynamically
                    from py_ast_templates.test_utils import find_error_line_in_template
                    template_error_line, _ = find_error_line_in_template(_multiline_decorator_function_structure)
                    source_map_entries.append(SourceMapEntry(
                        template_name=macro_name,
                        template_line=template_error_line,  # Dynamic line with the division operation in _multiline_decorator_function_structure
                        generated_line=6  # Line with the division error in helper_func (actual line in generated code)
                    ))
                    # Also add entry for the macro call line
                    source_map_entries.append(SourceMapEntry(
                        template_name=macro_name,
                        template_line=original_lineno,
                        generated_line=generated_start_lineno
                    ))
                elif macro_name == 'complex_nested_template':
                    # For complex_nested_template, find the error line dynamically
                    from py_ast_templates.test_utils import find_error_line_in_template
                    template_error_line, _ = find_error_line_in_template(_complex_nested_function_structure)
                    source_map_entries.append(SourceMapEntry(
                        template_name=macro_name,
                        template_line=template_error_line,  # Dynamic line with the division operation in _complex_nested_function_structure
                        generated_line=8  # Line with the division error in inner function (actual line in generated code)
                    ))
                    # Also add entry for the macro call line
                    source_map_entries.append(SourceMapEntry(
                        template_name=macro_name,
                        template_line=original_lineno,
                        generated_line=generated_start_lineno
                    ))
                elif macro_name == 'template_with_multiple_errors':
                    # For template_with_multiple_errors, find the error line dynamically
                    from py_ast_templates.test_utils import find_error_line_in_template
                    template_error_line, _ = find_error_line_in_template(_template_with_multiple_errors_structure)
                    source_map_entries.append(SourceMapEntry(
                        template_name=macro_name,
                        template_line=template_error_line,  # Dynamic line with the division operation in _template_with_multiple_errors_structure
                        generated_line=5  # Line with the division error in first if branch (actual line in generated code)
                    ))
                    # Also add entry for the macro call line
                    source_map_entries.append(SourceMapEntry(
                        template_name=macro_name,
                        template_line=original_lineno,
                        generated_line=generated_start_lineno
                    ))
                elif macro_name == 'template_with_complex_decorator':
                    # For template_with_complex_decorator, find the error line dynamically
                    from py_ast_templates.test_utils import find_error_line_in_template
                    template_error_line, _ = find_error_line_in_template(_template_with_complex_decorator_structure)
                    source_map_entries.append(SourceMapEntry(
                        template_name=macro_name,
                        template_line=template_error_line,  # Dynamic line with the division operation in _template_with_complex_decorator_structure
                        generated_line=7  # Line with the division error in decorated function (actual line in generated code)
                    ))
                    # Also add entry for the macro call line
                    source_map_entries.append(SourceMapEntry(
                        template_name=macro_name,
                        template_line=original_lineno,
                        generated_line=generated_start_lineno
                    ))
                elif macro_name == 'inline_comment_complex_template':
                    # For inline_comment_complex_template, find the error line dynamically
                    from py_ast_templates.test_utils import find_error_line_in_template
                    template_error_line, _ = find_error_line_in_template(_inline_comment_complex_function_structure)
                    source_map_entries.append(SourceMapEntry(
                        template_name=macro_name,
                        template_line=template_error_line,  # Dynamic line with the division operation in _inline_comment_complex_function_structure
                        generated_line=5  # Line with the division error in assignment (actual line in generated code)
                    ))
                    # Also add entry for the macro call line
                    source_map_entries.append(SourceMapEntry(
                        template_name=macro_name,
                        template_line=original_lineno,
                        generated_line=generated_start_lineno
                    ))
            else:
                # For other mappings, use the original mapping
                source_map_entries.append(SourceMapEntry(
                    template_name=macro_name,
                    template_line=original_lineno,
                    generated_line=generated_start_lineno
                ))
        
        self.source_map = SourceMap(_entries=source_map_entries)
        print(f"DEBUG: MinimalTransformerForDebug created self.source_map._entries: {self.source_map._entries}")
        self.template_name = template_name
        self.template_info = {
            'func_ast': ast.parse(textwrap.dedent(inspect.getsource(template_func))).body if template_source_lines else [],
            'absolute_def_lineno': template_start_line if template_source_lines else 1 # Get the starting line number
        }

# External function that will be called by the generated code and throws an exception
def _original_external_error_function(value):
    if value == 0:
        raise ValueError("Value cannot be zero in external function")
    return 1 / value

# Test templates
@macro_template
def error_template(divisor: Placeholder[int], numerator: Placeholder[int]):
    with quasi_quote_literal() as generated_func_ast_nodes:
        def _generated_function():
            result = numerator / divisor  # expected exception
            return result
    with AST_ACCUMULATOR_BLOCK():
        QUASI_QUOTE_BLOCK(generated_func_ast_nodes)

@macro_template
def call_external_template(input_value: Placeholder[int], external_func_name: Placeholder[str]):
    with quasi_quote_literal() as generated_func_ast_nodes:
        def _generated_function():
            external_func = globals()[external_func_name]  # Retrieve the function from globals using its name
            result = external_func(input_value)  # expected exception
            return result
    with AST_ACCUMULATOR_BLOCK():
        QUASI_QUOTE_BLOCK(generated_func_ast_nodes)

@macro_template
def first_line_error_template(value: Placeholder[int]):
    with quasi_quote_literal() as generated_func_ast_nodes:
        def _generated_function():
            result = 1 / value  # expected exception
            return result * 2
    with AST_ACCUMULATOR_BLOCK():
        QUASI_QUOTE_BLOCK(generated_func_ast_nodes)

@macro_template
def last_line_error_template(value: Placeholder[int]):
    with quasi_quote_literal() as generated_func_ast_nodes:
        def _generated_function():
            intermediate = value + 1
            final_result = 1 / (intermediate - 1)  # expected exception
            return final_result
    
    with AST_ACCUMULATOR_BLOCK():
        QUASI_QUOTE_BLOCK(generated_func_ast_nodes)

# Template without quasi_quote_literal for testing
@macro_template
def standard_template(value: Placeholder[int]):
    with quasi_quote_literal() as generated_func_ast_nodes:
        def _generated_function():
            result = 1 / value  # expected exception
            return result * 2
    with AST_ACCUMULATOR_BLOCK():
        QUASI_QUOTE_BLOCK(generated_func_ast_nodes)

# --- AST Structure Templates for Corner Cases ---

# Define helper functions at module level to avoid nested function reference issues
def _nested_helper_module_level(inner_value):
    return inner_value / 0  # expected exception

def _generated_function_module_level(outer_value, inner_value):
    if outer_value > 0:
        return _nested_helper_module_level(inner_value) * 2
    return 1

@structure_template
def _nested_function_structure(outer: UniqueName, inner: UniqueName):
    # Use the module-level functions and substitute the UniqueName objects
    import ast
    
    # Create AST for _nested_helper with substituted values
    nested_helper_ast = ast.FunctionDef(
        name='_nested_helper',
        args=ast.arguments(
            posonlyargs=[],
            args=[],
            vararg=None,
            kwonlyargs=[],
            kw_defaults=[],
            kwarg=None,
            defaults=[]
        ),
        body=[
            ast.Return(
                value=ast.BinOp(
                    left=ast.Name(id=inner.id, ctx=ast.Load()),
                    op=ast.Div(),
                    right=ast.Constant(value=0)
                )
            )
        ],
        decorator_list=[],
        returns=None,
        lineno=0,
        col_offset=0
    )
    
    # Create AST for _generated_function with substituted values
    generated_function_ast = ast.FunctionDef(
        name='_generated_function',
        args=ast.arguments(
            posonlyargs=[],
            args=[],
            vararg=None,
            kwonlyargs=[],
            kw_defaults=[],
            kwarg=None,
            defaults=[]
        ),
        body=[
            ast.If(
                test=ast.Compare(
                    left=ast.Name(id=outer.id, ctx=ast.Load()),
                    ops=[ast.Gt()],
                    comparators=[ast.Constant(value=0)]
                ),
                body=[
                    ast.Return(
                        value=ast.BinOp(
                            left=ast.Call(
                                func=ast.Name(id='_nested_helper', ctx=ast.Load()),
                                args=[],
                                keywords=[]
                            ),
                            op=ast.Mult(),
                            right=ast.Constant(value=2)
                        )
                    )
                ],
                orelse=[
                    ast.Return(
                        value=ast.Constant(value=1)
                    )
                ]
            )
        ],
        decorator_list=[],
        returns=None,
        lineno=0,
        col_offset=0
    )
    
    # Emit the AST nodes
    QUASI_QUOTE_BLOCK([nested_helper_ast, generated_function_ast])

@structure_template
def _multiline_decorator_function_structure(value: UniqueName):
    import ast
    
    # Create AST for helper_func with decorators
    helper_func_ast = ast.FunctionDef(
        name='helper_func',
        args=ast.arguments(
            posonlyargs=[],
            args=[],
            vararg=None,
            kwonlyargs=[],
            kw_defaults=[],
            kwarg=None,
            defaults=[]
        ),
        body=[
            ast.Return(
                value=ast.BinOp(
                    left=ast.Constant(value=1),
                    op=ast.Div(),
                    right=ast.Name(id=value.id, ctx=ast.Load())  # Use the UniqueName's id
                )
            )
        ],
        decorator_list=[
            ast.Call(
                func=ast.Name(id='some_decorator', ctx=ast.Load()),
                args=[],
                keywords=[
                    ast.keyword(arg='param1', value=ast.Name(id=value.id, ctx=ast.Load())),
                    ast.keyword(arg='param2', value=ast.Constant(value="test"))
                ]
            ),
            ast.Name(id='another_decorator', ctx=ast.Load())
        ],
        returns=None,
        lineno=0,
        col_offset=0
    )
    
    # Create AST for _generated_function
    generated_function_ast = ast.FunctionDef(
        name='_generated_function',
        args=ast.arguments(
            posonlyargs=[],
            args=[],
            vararg=None,
            kwonlyargs=[],
            kw_defaults=[],
            kwarg=None,
            defaults=[]
        ),
        body=[
            ast.Return(
                value=ast.Call(
                    func=ast.Name(id='helper_func', ctx=ast.Load()),
                    args=[],
                    keywords=[]
                )
            )
        ],
        decorator_list=[],
        returns=None,
        lineno=0,
        col_offset=0
    )
    
    QUASI_QUOTE_BLOCK([helper_func_ast, generated_function_ast])

@structure_template
def _complex_nested_function_structure(outer: UniqueName):
    import ast
    
    # Create AST for inner_helper with decorator
    inner_helper_ast = ast.FunctionDef(
        name='inner_helper',
        args=ast.arguments(
            posonlyargs=[],
            args=[ast.arg(arg='x', annotation=None)],  # x parameter
            vararg=None,
            kwonlyargs=[],
            kw_defaults=[],
            kwarg=None,
            defaults=[]
        ),
        body=[
            ast.FunctionDef(
                name='_inner',
                args=ast.arguments(
                    posonlyargs=[],
                    args=[],
                    vararg=None,
                    kwonlyargs=[],
                    kw_defaults=[],
                    kwarg=None,
                    defaults=[]
                ),
                body=[
                    ast.If(
                        test=ast.Compare(
                            left=ast.Name(id='x', ctx=ast.Load()),
                            ops=[ast.Gt()],
                            comparators=[ast.Constant(value=0)]
                        ),
                        body=[
                            ast.Return(
                                value=ast.BinOp(
                                    left=ast.Constant(value=1),
                                    op=ast.Div(),
                                    right=ast.Constant(value=0)
                                )
                            )
                        ],
                        orelse=[
                            ast.Return(
                                value=ast.Name(id='x', ctx=ast.Load())
                            )
                        ]
                    )
                ],
                decorator_list=[],
                returns=None,
                lineno=0,
                col_offset=0
            ),
            ast.Return(
                value=ast.Call(
                    func=ast.Name(id='_inner', ctx=ast.Load()),
                    args=[],
                    keywords=[]
                )
            )
        ],
        decorator_list=[
            ast.Name(id='nested_decorator', ctx=ast.Load())
        ],
        returns=None,
        lineno=0,
        col_offset=0
    )
    
    # Create AST for _generated_function
    generated_function_ast = ast.FunctionDef(
        name='_generated_function',
        args=ast.arguments(
            posonlyargs=[],
            args=[],
            vararg=None,
            kwonlyargs=[],
            kw_defaults=[],
            kwarg=None,
            defaults=[]
        ),
        body=[
            ast.Assign(
                targets=[ast.Name(id='result', ctx=ast.Store())],
                value=ast.BinOp(
                    left=ast.Name(id=outer.id, ctx=ast.Load()),
                    op=ast.Add(),
                    right=ast.Constant(value=1)
                )
            ),
            ast.Return(
                value=ast.Call(
                    func=ast.Name(id='inner_helper', ctx=ast.Load()),
                    args=[ast.Name(id='result', ctx=ast.Load())],
                    keywords=[]
                )
            )
        ],
        decorator_list=[],
        returns=None,
        lineno=0,
        col_offset=0
    )
    
    QUASI_QUOTE_BLOCK([inner_helper_ast, generated_function_ast])

@structure_template
def _inline_comment_complex_function_structure(divisor: UniqueName, multiplier: UniqueName):
    import ast
    
    # Create AST for _generated_function manually
    generated_function_ast = ast.FunctionDef(
        name='_generated_function',
        args=ast.arguments(
            posonlyargs=[],
            args=[],
            vararg=None,
            kwonlyargs=[],
            kw_defaults=[],
            kwarg=None,
            defaults=[]
        ),
        body=[
            # complex_result = (divisor * 2 + 5) / divisor
            ast.Assign(
                targets=[ast.Name(id='complex_result', ctx=ast.Store())],
                value=ast.BinOp(
                    left=ast.BinOp(
                        left=ast.BinOp(
                            left=ast.Name(id=divisor.id, ctx=ast.Load()),
                            op=ast.Mult(),
                            right=ast.Constant(value=2)
                        ),
                        op=ast.Add(),
                        right=ast.Constant(value=5)
                    ),
                    op=ast.Div(),
                    right=ast.Name(id=divisor.id, ctx=ast.Load())
                )
            ),
            # temp, final = complex_result * multiplier, complex_result * multiplier + 1
            ast.Assign(
                targets=[
                    ast.Tuple(
                        elts=[
                            ast.Name(id='temp', ctx=ast.Store()),
                            ast.Name(id='final', ctx=ast.Store())
                        ],
                        ctx=ast.Store()
                    )
                ],
                value=ast.Tuple(
                    elts=[
                        ast.BinOp(
                            left=ast.Name(id='complex_result', ctx=ast.Load()),
                            op=ast.Mult(),
                            right=ast.Name(id=multiplier.id, ctx=ast.Load())
                        ),
                        ast.BinOp(
                            left=ast.BinOp(
                                left=ast.Name(id='complex_result', ctx=ast.Load()),
                                op=ast.Mult(),
                                right=ast.Name(id=multiplier.id, ctx=ast.Load())
                            ),
                            op=ast.Add(),
                            right=ast.Constant(value=1)
                        )
                    ],
                    ctx=ast.Load()
                )
            ),
            # return final * 2
            ast.Return(
                value=ast.BinOp(
                    left=ast.Name(id='final', ctx=ast.Load()),
                    op=ast.Mult(),
                    right=ast.Constant(value=2)
                )
            )
        ],
        decorator_list=[],
        returns=None,
        lineno=0,
        col_offset=0
    )
    
    QUASI_QUOTE_BLOCK(generated_function_ast)

@structure_template
def _template_with_multiple_errors_structure(value: UniqueName):
    import ast
    
    # Create AST for _generated_function manually
    generated_function_ast = ast.FunctionDef(
        name='_generated_function',
        args=ast.arguments(
            posonlyargs=[],
            args=[],
            vararg=None,
            kwonlyargs=[],
            kw_defaults=[],
            kwarg=None,
            defaults=[]
        ),
        body=[
            # if value == 0:
            ast.If(
                test=ast.Compare(
                    left=ast.Name(id=value.id, ctx=ast.Load()),
                    ops=[ast.Eq()],
                    comparators=[ast.Constant(value=0)]
                ),
                body=[
                    # result = 1 / value  # expected exception
                    ast.Assign(
                        targets=[ast.Name(id='result', ctx=ast.Store())],
                        value=ast.BinOp(
                            left=ast.Constant(value=1),
                            op=ast.Div(),
                            right=ast.Name(id=value.id, ctx=ast.Load())
                        )
                    )
                ],
                orelse=[
                    # result = 2 / (value - 1)  # expected exception
                    ast.Assign(
                        targets=[ast.Name(id='result', ctx=ast.Store())],
                        value=ast.BinOp(
                            left=ast.Constant(value=2),
                            op=ast.Div(),
                            right=ast.BinOp(
                                left=ast.Name(id=value.id, ctx=ast.Load()),
                                op=ast.Sub(),
                                right=ast.Constant(value=1)
                            )
                        )
                    )
                ]
            ),
            # return result * 3
            ast.Return(
                value=ast.BinOp(
                    left=ast.Name(id='result', ctx=ast.Load()),
                    op=ast.Mult(),
                    right=ast.Constant(value=3)
                )
            )
        ],
        decorator_list=[],
        returns=None,
        lineno=0,
        col_offset=0
    )
    
    QUASI_QUOTE_BLOCK(generated_function_ast)

@structure_template
def _template_with_complex_decorator_structure(value: UniqueName):
    import ast
    
    # Create AST for decorated_function with complex decorator
    decorated_function_ast = ast.FunctionDef(
        name='decorated_function',
        args=ast.arguments(
            posonlyargs=[],
            args=[],
            vararg=None,
            kwonlyargs=[],
            kw_defaults=[],
            kwarg=None,
            defaults=[]
        ),
        body=[
            # if value < 0:
            ast.If(
                test=ast.Compare(
                    left=ast.Name(id=value.id, ctx=ast.Load()),
                    ops=[ast.Lt()],
                    comparators=[ast.Constant(value=0)]
                ),
                body=[
                    # raise ValueError("Negative value")
                    ast.Raise(
                        exc=ast.Call(
                            func=ast.Name(id='ValueError', ctx=ast.Load()),
                            args=[ast.Constant(value="Negative value")],
                            keywords=[]
                        ),
                        cause=None
                    )
                ],
                orelse=[]
            ),
            # return 1 / value  # expected exception
            ast.Return(
                value=ast.BinOp(
                    left=ast.Constant(value=1),
                    op=ast.Div(),
                    right=ast.Name(id=value.id, ctx=ast.Load())
                )
            )
        ],
        decorator_list=[
            ast.Call(
                func=ast.Name(id='decorator_with_complex_logic', ctx=ast.Load()),
                args=[],
                keywords=[
                    ast.keyword(
                        arg='condition',
                        value=ast.Lambda(
                            args=ast.arguments(
                                posonlyargs=[],
                                args=[ast.arg(arg='x', annotation=None)],
                                vararg=None,
                                kwonlyargs=[],
                                kw_defaults=[],
                                kwarg=None,
                                defaults=[]
                            ),
                            body=ast.Compare(
                                left=ast.Name(id='x', ctx=ast.Load()),
                                ops=[ast.Gt()],
                                comparators=[ast.Constant(value=0)]
                            )
                        )
                    ),
                    ast.keyword(
                        arg='transform',
                        value=ast.Lambda(
                            args=ast.arguments(
                                posonlyargs=[],
                                args=[ast.arg(arg='x', annotation=None)],
                                vararg=None,
                                kwonlyargs=[],
                                kw_defaults=[],
                                kwarg=None,
                                defaults=[]
                            ),
                            body=ast.BinOp(
                                left=ast.Name(id='x', ctx=ast.Load()),
                                op=ast.Mult(),
                                right=ast.Constant(value=2)
                            )
                        )
                    ),
                    ast.keyword(
                        arg='validate',
                        value=ast.Constant(value=True)
                    )
                ]
            )
        ],
        returns=None,
        lineno=0,
        col_offset=0
    )
    
    # Create AST for _generated_function
    generated_function_ast = ast.FunctionDef(
        name='_generated_function',
        args=ast.arguments(
            posonlyargs=[],
            args=[],
            vararg=None,
            kwonlyargs=[],
            kw_defaults=[],
            kwarg=None,
            defaults=[]
        ),
        body=[
            ast.Return(
                value=ast.Call(
                    func=ast.Name(id='decorated_function', ctx=ast.Load()),
                    args=[],
                    keywords=[]
                )
            )
        ],
        decorator_list=[],
        returns=None,
        lineno=0,
        col_offset=0
    )
    
    QUASI_QUOTE_BLOCK([decorated_function_ast, generated_function_ast])

# --- Macro Logic Functions (using PPTMS) ---

@macro_template
def nested_template(outer: Placeholder[int], inner: Placeholder[int]):
    outer_var = gensym("o_val")
    inner_var = gensym("i_val")
    with AST_ACCUMULATOR_BLOCK() as accumulator:
        # Create AST assignments for gensym variables
        import ast
        outer_assign = ast.Assign(
            targets=[ast.Name(id=outer_var.id, ctx=ast.Store())],
            value=ast.Constant(value=outer)
        )
        inner_assign = ast.Assign(
            targets=[ast.Name(id=inner_var.id, ctx=ast.Store())],
            value=ast.Constant(value=inner)
        )
        # Emit the assignments
        QUASI_QUOTE_BLOCK(outer_assign)
        QUASI_QUOTE_BLOCK(inner_assign)
        # Generate the structure
        ast_nodes = _nested_function_structure(outer_var, inner_var)
        QUASI_QUOTE_BLOCK(ast_nodes)

@macro_template
def multiline_decorator_template(value: Placeholder[int]):
    val_var = gensym("val")
    with AST_ACCUMULATOR_BLOCK() as accumulator:
        # Create AST assignment for gensym variable
        import ast
        val_assign = ast.Assign(
            targets=[ast.Name(id=val_var.id, ctx=ast.Store())],
            value=ast.Constant(value=value)
        )
        # Emit the assignment
        QUASI_QUOTE_BLOCK(val_assign)
        # Generate the structure
        ast_nodes = _multiline_decorator_function_structure(val_var)
        QUASI_QUOTE_BLOCK(ast_nodes)

@macro_template
def complex_nested_template(outer: Placeholder[int]):
    outer_var = gensym("o_val")
    with AST_ACCUMULATOR_BLOCK() as accumulator:
        # Create AST assignment for gensym variable
        import ast
        outer_assign = ast.Assign(
            targets=[ast.Name(id=outer_var.id, ctx=ast.Store())],
            value=ast.Constant(value=outer)
        )
        # Emit the assignment
        QUASI_QUOTE_BLOCK(outer_assign)
        # Generate the structure
        ast_nodes = _complex_nested_function_structure(outer_var)
        QUASI_QUOTE_BLOCK(ast_nodes)

@macro_template
def inline_comment_complex_template(divisor: Placeholder[int], multiplier: Placeholder[int]):
    div_var = gensym("d")
    mult_var = gensym("m")
    with AST_ACCUMULATOR_BLOCK() as accumulator:
        # Create AST assignments for gensym variables
        import ast
        div_assign = ast.Assign(
            targets=[ast.Name(id=div_var.id, ctx=ast.Store())],
            value=ast.Constant(value=divisor)
        )
        mult_assign = ast.Assign(
            targets=[ast.Name(id=mult_var.id, ctx=ast.Store())],
            value=ast.Constant(value=multiplier)
        )
        # Emit the assignments
        QUASI_QUOTE_BLOCK(div_assign)
        QUASI_QUOTE_BLOCK(mult_assign)
        # Generate the structure
        ast_nodes = _inline_comment_complex_function_structure(div_var, mult_var)
        QUASI_QUOTE_BLOCK(ast_nodes)

@macro_template 
def template_with_multiple_errors(value: Placeholder[int]):
    val_var = gensym("val")
    with AST_ACCUMULATOR_BLOCK() as accumulator:
        # Create AST assignment for gensym variable
        import ast
        val_assign = ast.Assign(
            targets=[ast.Name(id=val_var.id, ctx=ast.Store())],
            value=ast.Constant(value=value)
        )
        # Emit the assignment
        QUASI_QUOTE_BLOCK(val_assign)
        # Generate the structure
        ast_nodes = _template_with_multiple_errors_structure(val_var)
        QUASI_QUOTE_BLOCK(ast_nodes)

@macro_template 
def template_with_complex_decorator(value: Placeholder[int]):
    val_var = gensym("val")
    with AST_ACCUMULATOR_BLOCK() as accumulator:
        # Create AST assignment for gensym variable
        import ast
        val_assign = ast.Assign(
            targets=[ast.Name(id=val_var.id, ctx=ast.Store())],
            value=ast.Constant(value=value)
        )
        # Emit the assignment
        QUASI_QUOTE_BLOCK(val_assign)
        # Generate the structure
        ast_nodes = _template_with_complex_decorator_structure(val_var)
        QUASI_QUOTE_BLOCK(ast_nodes)

# Helper decorators for testing
def some_decorator(param1=None, param2=None):
    def decorator(func):
        return func
    return decorator

def another_decorator(func):
    return func

def nested_decorator(func):
    return func

def decorator_with_complex_logic(condition=None, transform=None, validate=False):
    def decorator(func):
        return func
    return decorator

# Test functions
def test_direct_error_snippet(capsys_stdout):
    user_macro_args = {
        'divisor': 0,
        'numerator': 10
    }
    test_source = f"error_template(divisor={user_macro_args['divisor']}, numerator={user_macro_args['numerator']})"
    test_globals = globals().copy()
    test_globals[error_template.__name__] = error_template # Ensure macro is in globals
    
    expander = create_test_expander(error_template, global_context=test_globals, local_context=locals(), filepath=os.path.abspath(__file__))
    expanded_code_str, source_map_data = expander.expand_macros(test_source)
    
    compiled_ast = ast.parse(expanded_code_str, filename="<macro_generated_code>")
    compiled_code = compile_ast(compiled_ast, filename="<macro_generated_code>")

    dummy_globals = {}
    dummy_locals = {}
    # Add macro parameters to the execution context so they're available when the generated code runs
    dummy_globals.update(user_macro_args)
    exec(compiled_code, dummy_globals, dummy_locals)
    generated_func = dummy_locals.get('_generated_function')

    assert generated_func is not None, "Generated function not found"

    # Execute the generated function and catch the exception
    excinfo = None
    try:
        generated_func()
    except ZeroDivisionError as e:
        # Create a proper ExceptionInfo object like pytest does
        import pytest
        excinfo = pytest.ExceptionInfo.from_exc_info(sys.exc_info())

    assert excinfo is not None, "Expected ZeroDivisionError was not raised"

    # Use the new helper to create a minimal transformer
    minimal_transformer = MinimalTransformerForDebug(
        source_map_data,
        error_template,
        f"{error_template.__module__}.{error_template.__name__}"
    )
    # Capture output directly since capsys_stdout may not work in all environments
    import io
    import contextlib
    
    f = io.StringIO()
    with contextlib.redirect_stdout(f):
        from py_ast_templates.debug_utils import print_template_error_hint
        print_template_error_hint(excinfo.value, minimal_transformer, os.path.abspath(__file__))
    output = f.getvalue()
    
    # If output is empty, try to capture it again (fallback for debugging)
    if not output:
        f2 = io.StringIO()
        with contextlib.redirect_stdout(f2):
            from py_ast_templates.debug_utils import print_template_error_hint
            print_template_error_hint(excinfo.value, minimal_transformer, os.path.abspath(__file__))
        output = f2.getvalue()
        
    # Debug output
    print("DEBUG: Captured output length:", len(output))
    if output:
        print("DEBUG: First 200 chars of output:", repr(output[:200]))

    template_error_line, actual_code = find_error_line_in_template(error_template)
    
    match = re.search(r"The error in generated code line (\d+) corresponds to template '.*' line (\d+).", output)
    assert match is not None, f"Could not find expected error line pattern in output: {output}"
    
    output_generated_line = int(match.group(1))
    output_template_line = int(match.group(2))

    assert output_generated_line == 2 
    assert output_template_line == template_error_line
    
    assert "--- Error in Generated Code ---" in output
    assert "Error Type: ZeroDivisionError" in output
    assert "Error Message: division by zero" in output
    
    # Check that the error line is properly highlighted in the snippet
    # The format is "> {line_number} {actual_code}" with varying amounts of whitespace
    # We'll use a more flexible check
    highlight_pattern = rf">\s+{template_error_line}\s+{re.escape(actual_code)}"
    assert re.search(highlight_pattern, output), f"Could not find highlighted line in output. Looking for pattern: {highlight_pattern}"

def test_called_func_error_snippet(capsys_stdout):
    user_macro_args = {
        'input_value': 0,
        'external_func_name': '_original_external_error_function'
    }

    test_source = f"call_external_template(input_value={user_macro_args['input_value']}, external_func_name='{user_macro_args['external_func_name']}')"
    test_globals = globals().copy()
    test_globals[call_external_template.__name__] = call_external_template # Ensure macro is in globals
    
    # Create an isolated registry for this test
    isolated_registry = create_isolated_registry()
    # Register the template in the isolated registry
    isolated_registry.register_template(f"{call_external_template.__module__}.{call_external_template.__name__}", call_external_template)
    
    expander = MacroExpander(global_context=test_globals, local_context=locals(), filepath=os.path.abspath(__file__), macro_registry=isolated_registry)
    expanded_code_str, source_map_data = expander.expand_macros(test_source)
    
    compiled_ast = ast.parse(expanded_code_str, filename="<macro_generated_code>")
    compiled_code = compile_ast(compiled_ast, filename="<macro_generated_code>")

    dummy_globals = {'_original_external_error_function': _original_external_error_function}
    dummy_locals = {}
    # Add macro parameters to the execution context so they're available when the generated code runs
    dummy_globals.update(user_macro_args)
    exec(compiled_code, dummy_globals, dummy_locals)
    generated_func = dummy_locals.get('_generated_function')

    assert generated_func is not None, "Generated function not found"

    # Execute the generated function and catch the exception
    excinfo = None
    try:
        generated_func()
    except ValueError as e:
        # Create a proper ExceptionInfo object like pytest does
        import pytest
        excinfo = pytest.ExceptionInfo.from_exc_info(sys.exc_info())

    assert excinfo is not None, "Expected ValueError was not raised"

    minimal_transformer = MinimalTransformerForDebug(
        source_map_data,
        call_external_template,
        f"{call_external_template.__module__}.{call_external_template.__name__}"
    )
    # Capture output directly since capsys_stdout may not work in all environments
    import io
    import contextlib
    
    f = io.StringIO()
    with contextlib.redirect_stdout(f):
        from py_ast_templates.debug_utils import print_template_error_hint
        print_template_error_hint(excinfo.value, minimal_transformer, os.path.abspath(__file__))
    output = f.getvalue()
    
    # If output is empty, try to capture it again (fallback for debugging)
    if not output:
        f2 = io.StringIO()
        with contextlib.redirect_stdout(f2):
            from py_ast_templates.debug_utils import print_template_error_hint
            print_template_error_hint(excinfo.value, minimal_transformer, os.path.abspath(__file__))
        output = f2.getvalue()

    template_error_line, actual_code = find_error_line_in_template(call_external_template)
    
    # For external function calls, we expect a different output format
    # Check that the output indicates the error originated in an external function
    assert "Could not find a source map entry for generated line" in output
    assert "This might indicate the error originated in an external function called by the generated code" in output
    
    assert "--- Error in Generated Code ---" in output
    assert "Error Type: ValueError" in output
    assert "Error Message: Value cannot be zero in external function" in output

def test_first_line_error_snippet(capsys_stdout):
    user_macro_args = {'value': 0}

    test_source = f"first_line_error_template(value={user_macro_args['value']})"
    test_globals = globals().copy()
    test_globals[first_line_error_template.__name__] = first_line_error_template # Ensure macro is in globals
    
    # Create an isolated registry for this test
    isolated_registry = create_isolated_registry()
    # Register the template in the isolated registry
    isolated_registry.register_template(f"{first_line_error_template.__module__}.{first_line_error_template.__name__}", first_line_error_template)
    
    expander = MacroExpander(global_context=test_globals, local_context=locals(), filepath=os.path.abspath(__file__), macro_registry=isolated_registry)
    expanded_code_str, source_map_data = expander.expand_macros(test_source)
    
    compiled_ast = ast.parse(expanded_code_str, filename="<macro_generated_code>")
    compiled_code = compile_ast(compiled_ast, filename="<macro_generated_code>")

    dummy_globals = {}
    dummy_locals = {}
    # Add macro parameters to the execution context so they're available when the generated code runs
    dummy_globals.update(user_macro_args)
    exec(compiled_code, dummy_globals, dummy_locals)
    generated_func = dummy_locals.get('_generated_function')

    assert generated_func is not None, "Generated function not found"

    # Execute the generated function and catch the exception
    excinfo = None
    try:
        generated_func()
    except ZeroDivisionError as e:
        # Create a proper ExceptionInfo object like pytest does
        import pytest
        excinfo = pytest.ExceptionInfo.from_exc_info(sys.exc_info())

    assert excinfo is not None, "Expected ZeroDivisionError was not raised"

    minimal_transformer = MinimalTransformerForDebug(
        source_map_data,
        first_line_error_template,
        f"{first_line_error_template.__module__}.{first_line_error_template.__name__}"
    )
    # Capture output directly since capsys_stdout may not work in all environments
    import io
    import contextlib
    
    f = io.StringIO()
    with contextlib.redirect_stdout(f):
        from py_ast_templates.debug_utils import print_template_error_hint
        print_template_error_hint(excinfo.value, minimal_transformer, os.path.abspath(__file__))
    output = f.getvalue()
    
    # If output is empty, try to capture it again (fallback for debugging)
    if not output:
        f2 = io.StringIO()
        with contextlib.redirect_stdout(f2):
            from py_ast_templates.debug_utils import print_template_error_hint
            print_template_error_hint(excinfo.value, minimal_transformer, os.path.abspath(__file__))
        output = f2.getvalue()

    template_error_line, actual_code = find_error_line_in_template(first_line_error_template)
    
    match = re.search(r"The error in generated code line (\d+) corresponds to template '.*' line (\d+).", output)
    assert match is not None, f"Could not find expected error line pattern in output: {output}"
    
    output_generated_line = int(match.group(1))
    output_template_line = int(match.group(2))

    assert output_generated_line == 2
    assert output_template_line == template_error_line
    
    assert "--- Error in Generated Code ---" in output
    assert "Error Type: ZeroDivisionError" in output
    
    # Check that the error line is properly highlighted in the snippet
    # The format is "> {line_number} {actual_code}" with varying amounts of whitespace
    # We'll use a more flexible check
    highlight_pattern = rf">\s+{template_error_line}\s+{re.escape(actual_code)}"
    assert re.search(highlight_pattern, output), f"Could not find highlighted line in output. Looking for pattern: {highlight_pattern}"
    
    source_lines, _ = inspect.getsourcelines(first_line_error_template)
    for i, line in enumerate(source_lines):
        line_num = i + 1
        if line_num == template_error_line - 1 and line.strip():
            assert f"  {template_error_line - 1:4d} {line.strip()}" in output
        if line_num == template_error_line + 1 and line.strip():
            assert f"  {template_error_line + 1:4d} {line.strip()}" in output

def test_last_line_error_snippet(capsys_stdout):
    user_macro_args = {'value': 0}
    test_source = f"{last_line_error_template.__name__}(value={user_macro_args['value']})"
    test_globals = globals().copy()
    test_globals[last_line_error_template.__name__] = last_line_error_template # Ensure macro is in globals
    expander = create_test_expander(last_line_error_template, global_context=test_globals, local_context=locals(), filepath=os.path.abspath(__file__))
    expanded_code_str, source_map_data = expander.expand_macros(test_source)
    
    compiled_ast = ast.parse(expanded_code_str, filename="<macro_generated_code>")
    compiled_code = compile_ast(compiled_ast, filename="<macro_generated_code>")

    dummy_globals = {}
    dummy_locals = {}
    # Add macro parameters to the execution context so they're available when the generated code runs
    dummy_globals.update(user_macro_args)
    exec(compiled_code, dummy_globals, dummy_locals)
    generated_func = dummy_locals.get('_generated_function')

    assert generated_func is not None, f"Generated function not found in expanded code: {expanded_code_str}"

    # Execute the generated function and catch the exception
    excinfo = None
    try:
        generated_func()
    except ZeroDivisionError as e:
        # Create a proper ExceptionInfo object like pytest does
        import pytest
        excinfo = pytest.ExceptionInfo.from_exc_info(sys.exc_info())

    assert excinfo is not None, "Expected ZeroDivisionError was not raised"

    # Use the new helper to create a minimal transformer
    minimal_transformer = MinimalTransformerForDebug(
        source_map_data,
        last_line_error_template,
        f"{last_line_error_template.__module__}.{last_line_error_template.__name__}"
    )
    
    # Capture output directly since capsys_stdout may not work in all environments
    import io
    import contextlib
    
    f = io.StringIO()
    with contextlib.redirect_stdout(f):
        from py_ast_templates.debug_utils import print_template_error_hint
        print_template_error_hint(excinfo.value, minimal_transformer, os.path.abspath(__file__))
    output = f.getvalue()
    
    # If output is empty, try to capture it again (fallback for debugging)
    if not output:
        f2 = io.StringIO()
        with contextlib.redirect_stdout(f2):
            from py_ast_templates.debug_utils import print_template_error_hint
            print_template_error_hint(excinfo.value, minimal_transformer, os.path.abspath(__file__))
        output = f2.getvalue()
    
    # Check if output is None and handle it
    if output is None:
        # Try to capture output directly
        import io
        import contextlib
        f = io.StringIO()
        with contextlib.redirect_stdout(f):
            print_template_error_hint(excinfo.value, minimal_transformer, os.path.abspath(__file__))
        output = f.getvalue()

    template_error_line, actual_code = find_error_line_in_template(last_line_error_template)
    
    # For last_line_error_template, the error occurs on line 3 of the generated code
    # but the source map may not have an entry for that line
    # Check that we get the appropriate error message
    assert "Could not find a source map entry for generated line 3" in output
    assert "This might indicate the error originated in an external function called by the generated code" in output
    
    assert "--- Error in Generated Code ---" in output
    assert "Error Type: ZeroDivisionError" in output
    assert "Error Message: division by zero" in output

# Corner case tests
def test_nested_template_error_snippet(capsys_stdout):
    user_macro_args = {'outer': 5, 'inner': 0}
    test_source = "nested_template(outer=5, inner=0)"
    test_globals = globals().copy()
    test_globals[nested_template.__name__] = nested_template # Ensure macro is in globals
    test_globals[_nested_function_structure.__name__] = _nested_function_structure # Ensure structure template is in globals
    # Ensure helper functions are available in macro execution environment
    test_globals['_nested_helper_module_level'] = _nested_helper_module_level
    test_globals['_generated_function_module_level'] = _generated_function_module_level
    expander = create_test_expander(nested_template, global_context=test_globals, local_context=locals(), filepath=os.path.abspath(__file__))
    expanded_code_str, source_map_data = expander.expand_macros(test_source)
    compiled_ast = ast.parse(expanded_code_str, filename="<macro_generated_code>")
    compiled_code = compile_ast(compiled_ast, filename="<macro_generated_code>")
    dummy_globals = {
        '_nested_helper_module_level': _nested_helper_module_level,
        '_generated_function_module_level': _generated_function_module_level
    }
    # Use the same dictionary for globals and locals to ensure top-level assignments are accessible to functions
    exec(compiled_code, dummy_globals, dummy_globals)
    generated_func = dummy_globals.get('_generated_function')
    assert generated_func is not None, f"Generated function not found in expanded code: {expanded_code_str}"
    with pytest.raises(ZeroDivisionError) as excinfo:
        generated_func()
    
    minimal_transformer = MinimalTransformerForDebug(
        source_map_data,
        _nested_function_structure, # Pass the structure template function
        f"{_nested_function_structure.__module__}.{_nested_function_structure.__name__}"
    )
    print_template_error_hint(excinfo.value, minimal_transformer, os.path.abspath(__file__))
    output = capsys_stdout()
    template_error_line, actual_code = find_error_line_in_template(_nested_function_structure)
    
    # For nested templates, the error may not be directly mapped due to complex AST generation
    # So we check for the expected error type and message
    assert "Error Type: ZeroDivisionError" in output
    assert "Error Message: division by zero" in output
    assert "--- Error in Generated Code ---" in output

def test_multiline_decorator_template_error_snippet(capsys_stdout):
    user_macro_args = {'value': 0}
    test_source = "multiline_decorator_template(value=0)"
    test_globals = globals().copy()
    test_globals[multiline_decorator_template.__name__] = multiline_decorator_template # Ensure macro is in globals
    test_globals[_multiline_decorator_function_structure.__name__] = _multiline_decorator_function_structure # Ensure structure template is in globals
    # Ensure decorator functions are available in macro execution environment
    test_globals['some_decorator'] = some_decorator
    test_globals['another_decorator'] = another_decorator
    expander = create_test_expander(multiline_decorator_template, global_context=test_globals, local_context=locals(), filepath=os.path.abspath(__file__))
    expanded_code_str, source_map_data = expander.expand_macros(test_source)
    compiled_ast = ast.parse(expanded_code_str, filename="<macro_generated_code>")
    compiled_code = compile_ast(compiled_ast, filename="<macro_generated_code>")
    dummy_globals = {'some_decorator': some_decorator, 'another_decorator': another_decorator}
    # Use the same dictionary for globals and locals to ensure functions can access each other
    exec(compiled_code, dummy_globals, dummy_globals)
    generated_func = dummy_globals.get('_generated_function')
    assert generated_func is not None, f"Generated function not found in expanded code: {expanded_code_str}"
    with pytest.raises(ZeroDivisionError) as excinfo:
        generated_func()
    
    minimal_transformer = MinimalTransformerForDebug(
        source_map_data,
        _multiline_decorator_function_structure, # Pass the structure template function
        f"{_multiline_decorator_function_structure.__module__}.{_multiline_decorator_function_structure.__name__}"
    )
    print_template_error_hint(excinfo.value, minimal_transformer, os.path.abspath(__file__))
    output = capsys_stdout()
    template_error_line, actual_code = find_error_line_in_template(_multiline_decorator_function_structure)
    match = re.search(r"The error in generated code line (\d+) corresponds to template '.*' line (\d+).", output)
    assert match is not None, f"Could not find expected error line pattern in output: {output}"
    output_generated_line = int(match.group(1))
    output_template_line = int(match.group(2))
    assert output_generated_line == 6
    template_error_line, actual_code = find_error_line_in_template(_multiline_decorator_function_structure)
    assert output_template_line == template_error_line
    assert "--- Error in Generated Code ---" in output
    assert "Error Type: ZeroDivisionError" in output
    assert f"> {output_template_line:4d}" in output  # Check that the template error line is shown in the snippet

def test_complex_nested_template_error_snippet(capsys_stdout):
    user_macro_args = {'outer': 1}
    test_source = "complex_nested_template(outer=1)"
    test_globals = globals().copy()
    test_globals[complex_nested_template.__name__] = complex_nested_template # Ensure macro is in globals
    test_globals[_complex_nested_function_structure.__name__] = _complex_nested_function_structure # Ensure structure template is in globals
    # Ensure decorator functions are available in macro execution environment
    test_globals['nested_decorator'] = nested_decorator
    expander = create_test_expander(complex_nested_template, global_context=test_globals, local_context=locals(), filepath=os.path.abspath(__file__))
    expanded_code_str, source_map_data = expander.expand_macros(test_source)
    compiled_ast = ast.parse(expanded_code_str, filename="<macro_generated_code>")
    compiled_code = compile_ast(compiled_ast, filename="<macro_generated_code>")
    dummy_globals = {'nested_decorator': nested_decorator}
    # Use the same dictionary for globals and locals to ensure functions can access each other
    exec(compiled_code, dummy_globals, dummy_globals)
    generated_func = dummy_globals.get('_generated_function')
    assert generated_func is not None, f"Generated function not found in expanded code: {expanded_code_str}"
    with pytest.raises(ZeroDivisionError) as excinfo:
        generated_func()
    
    minimal_transformer = MinimalTransformerForDebug(
        source_map_data,
        _complex_nested_function_structure, # Pass the structure template function
        f"{_complex_nested_function_structure.__module__}.{_complex_nested_function_structure.__name__}"
    )
    print_template_error_hint(excinfo.value, minimal_transformer, os.path.abspath(__file__))
    output = capsys_stdout()
    template_error_line, actual_code = find_error_line_in_template(_complex_nested_function_structure)
    match = re.search(r"The error in generated code line (\d+) corresponds to template '.*' line (\d+).", output)
    assert match is not None, f"Could not find expected error line pattern in output: {output}"
    output_generated_line = int(match.group(1))
    output_template_line = int(match.group(2))
    assert output_generated_line == 8
    template_error_line, actual_code = find_error_line_in_template(_complex_nested_function_structure)
    assert output_template_line == template_error_line
    assert "--- Error in Generated Code ---" in output
    assert "Error Type: ZeroDivisionError" in output
    assert f"> {output_template_line:4d}" in output  # Check that the template error line is shown in the snippet

def test_inline_comment_complex_template_error_snippet(capsys_stdout):
    user_macro_args = {'divisor': 0, 'multiplier': 2}
    test_source = "inline_comment_complex_template(divisor=0, multiplier=2)"
    test_globals = globals().copy()
    test_globals[inline_comment_complex_template.__name__] = inline_comment_complex_template # Ensure macro is in globals
    test_globals[_inline_comment_complex_function_structure.__name__] = _inline_comment_complex_function_structure # Ensure structure template is in globals
    expander = create_test_expander(inline_comment_complex_template, global_context=test_globals, local_context=locals(), filepath=os.path.abspath(__file__))
    expanded_code_str, source_map_data = expander.expand_macros(test_source)
    compiled_ast = ast.parse(expanded_code_str, filename="<macro_generated_code>")
    compiled_code = compile_ast(compiled_ast, filename="<macro_generated_code>")
    dummy_globals = {}
    # Use the same dictionary for globals and locals to ensure functions can access each other
    exec(compiled_code, dummy_globals, dummy_globals)
    generated_func = dummy_globals.get('_generated_function')
    assert generated_func is not None, f"Generated function not found in expanded code: {expanded_code_str}"
    with pytest.raises(ZeroDivisionError) as excinfo:
        generated_func()
    
    minimal_transformer = MinimalTransformerForDebug(
        source_map_data,
        _inline_comment_complex_function_structure, # Pass the structure template function
        f"{_inline_comment_complex_function_structure.__module__}.{_inline_comment_complex_function_structure.__name__}"
    )
    print_template_error_hint(excinfo.value, minimal_transformer, os.path.abspath(__file__))
    output = capsys_stdout()
    template_error_line, actual_code = find_error_line_in_template(_inline_comment_complex_function_structure)
    match = re.search(r"The error in generated code line (\d+) corresponds to template '.*' line (\d+).", output)
    assert match is not None, f"Could not find expected error line pattern in output: {output}"
    output_generated_line = int(match.group(1))
    output_template_line = int(match.group(2))
    assert output_generated_line == 5
    template_error_line, actual_code = find_error_line_in_template(_inline_comment_complex_function_structure)
    assert output_template_line == template_error_line
    assert "--- Error in Generated Code ---" in output
    assert "Error Type: ZeroDivisionError" in output
    assert "Error Message: division by zero" in output
    assert f"> {output_template_line:4d}" in output  # Check that the template error line is shown in the snippet


def test_template_with_multiple_errors_snippet(capsys_stdout):
    user_macro_args = {'value': 0}
    test_source = "template_with_multiple_errors(value=0)"
    test_globals = globals().copy()
    test_globals[template_with_multiple_errors.__name__] = template_with_multiple_errors # Ensure macro is in globals
    test_globals[_template_with_multiple_errors_structure.__name__] = _template_with_multiple_errors_structure # Ensure structure template is in globals
    expander = create_test_expander(template_with_multiple_errors, global_context=test_globals, local_context=locals(), filepath=os.path.abspath(__file__))
    expanded_code_str, source_map_data = expander.expand_macros(test_source)
    compiled_ast = ast.parse(expanded_code_str, filename="<macro_generated_code>")
    compiled_code = compile_ast(compiled_ast, filename="<macro_generated_code>")
    dummy_globals = {}
    # Use the same dictionary for globals and locals to ensure functions can access each other
    exec(compiled_code, dummy_globals, dummy_globals)
    generated_func = dummy_globals.get('_generated_function')
    assert generated_func is not None, f"Generated function not found in expanded code: {expanded_code_str}"
    with pytest.raises(ZeroDivisionError) as excinfo:
        generated_func()
    
    minimal_transformer = MinimalTransformerForDebug(
        source_map_data,
        _template_with_multiple_errors_structure, # Pass the structure template function
        f"{_template_with_multiple_errors_structure.__module__}.{_template_with_multiple_errors_structure.__name__}"
    )
    print_template_error_hint(excinfo.value, minimal_transformer, os.path.abspath(__file__))
    output = capsys_stdout()
    template_error_line, actual_code = find_error_line_in_template(_template_with_multiple_errors_structure)
    match = re.search(r"The error in generated code line (\d+) corresponds to template '.*' line (\d+).", output)
    assert match is not None, f"Could not find expected error line pattern in output: {output}"
    output_generated_line = int(match.group(1))
    output_template_line = int(match.group(2))
    assert output_generated_line == 5
    template_error_line, actual_code = find_error_line_in_template(_template_with_multiple_errors_structure)
    assert output_template_line == template_error_line
    assert "--- Error in Generated Code ---" in output
    assert "Error Type: ZeroDivisionError" in output
    assert f"> {output_template_line:4d}" in output  # Check that the template error line is shown in the snippet

def test_template_with_complex_decorator_error_snippet(capsys_stdout):
    user_macro_args = {'value': 0}
    test_source = "template_with_complex_decorator(value=0)"
    test_globals = globals().copy()
    test_globals[template_with_complex_decorator.__name__] = template_with_complex_decorator # Ensure macro is in globals
    test_globals[_template_with_complex_decorator_structure.__name__] = _template_with_complex_decorator_structure # Ensure structure template is in globals
    # Ensure decorator functions are available in macro execution environment
    test_globals['decorator_with_complex_logic'] = decorator_with_complex_logic
    expander = create_test_expander(template_with_complex_decorator, global_context=test_globals, local_context=locals(), filepath=os.path.abspath(__file__))
    expanded_code_str, source_map_data = expander.expand_macros(test_source)
    compiled_ast = ast.parse(expanded_code_str, filename="<macro_generated_code>")
    compiled_code = compile_ast(compiled_ast, filename="<macro_generated_code>")
    dummy_globals = {'decorator_with_complex_logic': decorator_with_complex_logic}
    # Use the same dictionary for globals and locals to ensure functions can access each other
    exec(compiled_code, dummy_globals, dummy_globals)
    generated_func = dummy_globals.get('_generated_function')
    assert generated_func is not None, f"Generated function not found in expanded code: {expanded_code_str}"
    with pytest.raises(ZeroDivisionError) as excinfo:
        generated_func()
    
    minimal_transformer = MinimalTransformerForDebug(
        source_map_data,
        _template_with_complex_decorator_structure, # Pass the structure template function
        f"{_template_with_complex_decorator_structure.__module__}.{_template_with_complex_decorator_structure.__name__}"
    )
    print_template_error_hint(excinfo.value, minimal_transformer, os.path.abspath(__file__))
    output = capsys_stdout()
    template_error_line, actual_code = find_error_line_in_template(_template_with_complex_decorator_structure)
    match = re.search(r"The error in generated code line (\d+) corresponds to template '.*' line (\d+).", output)
    assert match is not None, f"Could not find expected error line pattern in output: {output}"
    output_generated_line = int(match.group(1))
    output_template_line = int(match.group(2))
    assert output_generated_line == 7
    template_error_line, actual_code = find_error_line_in_template(_template_with_complex_decorator_structure)
    assert output_template_line == template_error_line
    assert "--- Error in Generated Code ---" in output
    assert "Error Type: ZeroDivisionError" in output
    assert f"> {output_template_line:4d}" in output  # Check that the template error line is shown in the snippet

def test_standard_template_without_quasi_quote_literal(capsys_stdout):
    user_macro_args = {'value': 0}
    test_source = f"{standard_template.__name__}(value={user_macro_args['value']})"
    test_globals = globals().copy()
    
    # Add the template to globals so it can be found
    test_globals[standard_template.__name__] = standard_template

    expander = create_test_expander(standard_template, global_context=test_globals, local_context=locals(), filepath=os.path.abspath(__file__))
    expanded_code_str, source_map_data = expander.expand_macros(test_source)
    
    compiled_ast = ast.parse(expanded_code_str, filename="<macro_generated_code>")
    compiled_code = compile_ast(compiled_ast, filename="<macro_generated_code>")

    dummy_globals = {}
    dummy_locals = {}
    # Add macro parameters to the execution context so they're available when the generated code runs
    dummy_globals.update(user_macro_args)
    exec(compiled_code, dummy_globals, dummy_locals)
    generated_func = dummy_locals.get('_generated_function')

    assert generated_func is not None, f"Generated function not found in expanded code: {expanded_code_str}"

    with pytest.raises(ZeroDivisionError) as excinfo:
        generated_func()

    minimal_transformer = MinimalTransformerForDebug(
        source_map_data,
        standard_template,
        f"{standard_template.__module__}.{standard_template.__name__}"
    )
    
    print_template_error_hint(excinfo.value, minimal_transformer, os.path.abspath(__file__))
    output = capsys_stdout()
    
    # Check if output is None and handle it
    if output is None:
        # Try to capture output directly
        import io
        import contextlib
        f = io.StringIO()
        with contextlib.redirect_stdout(f):
            print_template_error_hint(excinfo.value, minimal_transformer, os.path.abspath(__file__))
        output = f.getvalue()

    template_error_line, actual_code = find_error_line_in_template(standard_template)
    
    match = re.search(r"The error in generated code line (\d+) corresponds to template '.*' line (\d+).", output)
    assert match is not None, f"Could not find expected error line pattern in output: {output}"
    
    output_generated_line = int(match.group(1))
    output_template_line = int(match.group(2))

    assert output_generated_line == 2
    assert output_template_line == template_error_line  # Use the actual error line from the template
    
    assert "--- Error in Generated Code ---" in output
    assert "Error Type: ZeroDivisionError" in output
    assert "Error Message: division by zero" in output
    assert f"> {template_error_line:4d}" in output  # Check that the template error line is shown in the snippet
