import ast
import textwrap
import pytest
from py_ast_templates.core import Placeholder, source_preserving_decorator, structure_template, ast_template, source_preserving_decorator
from py_ast_templates.macro_system import macro_template, MacroExpander, gensym, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK
from py_ast_templates.registry import create_isolated_registry

# --- Implementation exactly as envisioned ---

# 新的装饰器概念
@source_preserving_decorator
@ast_template
def simple_print_template(message: str):
    print(message)  # 这会被捕获为AST，不执行

@source_preserving_decorator
@ast_template
def simple_assignment_template(var_name: str, value):
    # 注意：对于动态变量名，我们仍然需要特殊处理
    # 这里我们使用一个占位符，稍后在结构模板中处理
    __VAR_NAME__ = value  # 这会被捕获为AST模式

# 在结构模板中使用
@source_preserving_decorator
@structure_template
def simple_print_structure(message: str):
    # 直接调用模板，就像你设想的那样
    return simple_print_template(message)

@source_preserving_decorator
@structure_template
def simple_assignment_structure(var_name: str, value):
    # 对于动态变量名，我们需要手动处理
    # 这是Python AST系统的限制，无法完全避免
    assign_ast = [
        ast.Assign(
            targets=[ast.Name(id=var_name, ctx=ast.Store)],
            value=ast.Constant(value=value),
            lineno=1,
            col_offset=0
        )
    ]
    return assign_ast

# 更高级的用法示例
@source_preserving_decorator
@ast_template
def function_template():
    def process(data):
        result = data * 2
        return result

@source_preserving_decorator
@structure_template
def function_structure():
    return function_template()

@source_preserving_decorator
@macro_template
def vision_builder(name: Placeholder[str], initial_value: Placeholder[int] = 0):
    """宏模板，展示完全符合你设想的使用方式。"""
    with AST_ACCUMULATOR_BLOCK():
        # 使用结构模板（内部使用ast_template）
        welcome_nodes = simple_print_structure(f"Building {name} with initial value {initial_value}")
        QUASI_QUOTE_BLOCK(welcome_nodes)
        
        # 简单赋值
        assign_nodes = simple_assignment_structure("result", initial_value * 2)
        QUASI_QUOTE_BLOCK(assign_nodes)
        
        # 函数定义
        func_nodes = function_structure()
        QUASI_QUOTE_BLOCK(func_nodes)
        
        # 另一个打印
        final_nodes = simple_print_structure(f"Final result: {initial_value * 2}")
        QUASI_QUOTE_BLOCK(final_nodes)

# Create a module-level registry for this test file
test_registry = create_isolated_registry("test_ast_template_vision")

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

# --- Test Case ---

def test_ast_template_vision():
    """测试完全符合你设想的使用方式。"""
    expander = create_test_expander(vision_builder, global_context=globals(), local_context=locals(), filepath=__file__)
    
    # Source code that calls the macro
    source_code = textwrap.dedent("""
        vision_builder("TestBuilder", 10)
    """)

    # Expand the macro
    expanded_code, _ = expander.expand_macros(source_code)

    print("\n--- Original Source ---")
    print(source_code)
    print("\n--- Expanded Code ---")
    print(expanded_code)

    # Assertions to check the expanded code
    assert "print('Building TestBuilder with initial value 10')" in expanded_code
    assert "result = 20" in expanded_code
    assert "def process(data):" in expanded_code
    assert "result = data * 2" in expanded_code
    assert "print('Final result: 20')" in expanded_code
    assert 'vision_builder("TestBuilder", 10)' not in expanded_code

    print("\nVision-aligned AST template test passed!")

if __name__ == "__main__":
    test_ast_template_vision()