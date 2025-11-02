# AST Template Feature Documentation

This document explains the new `ast_template` feature in the `py_ast_templates` library, which allows you to capture Python code as AST templates without executing it.

## Overview

The `@ast_template` decorator captures a function's body as an AST template that can be instantiated with specific values. This provides a more elegant way to define AST structures compared to manual AST construction.

## Usage

### Basic Usage

```python
from py_ast_templates.core import ast_template

@ast_template
def simple_print_template(message):
    print(message)

# Apply the template with specific values (both ways work)
ast_nodes = simple_print_template.apply(message="Hello, World!")
ast_nodes = simple_print_template("Hello, World!")  # 更简洁的语法
```

### Using in Structure Templates

```python
from py_ast_templates.core import ast_template, structure_template
from py_ast_templates.macro_system import QUASI_QUOTE_BLOCK

# 定义AST模板
@ast_template
def simple_function_template():
    def calculate(x, y):
        result = x + y
        return result

@structure_template
def function_structure():
    """Structure template that creates a function using ast_template."""
    # 直接调用模板，就像你设想的那样
    ast_nodes = simple_function_template()
    return ast_nodes

@macro_template
def my_macro():
    with AST_ACCUMULATOR_BLOCK():
        func_nodes = function_structure()
        QUASI_QUOTE_BLOCK(func_nodes)
```

## Benefits

1. **Elegance**: Write Python code naturally instead of constructing AST nodes manually
2. **Readability**: Templates are easier to read and understand than manual AST construction
3. **Maintainability**: Changes to templates are easier to make and verify
4. **Reusability**: Templates can be reused across different structure templates
5. **Gensym Integration**: Works seamlessly with `gensym` symbols for hygienic variable generation

## Limitations

1. **String Parameter Substitution**: For dynamic variable names passed as strings, you still need manual AST construction
2. **Complex Parameter Substitution**: Complex parameter substitution patterns may require special handling
3. **Template Structure**: Templates must have a fixed structure; conditional logic in templates is executed during capture, not application

## Best Practices

1. Use `@ast_template` for fixed code patterns that don't require dynamic variable names
2. Use `gensym` symbols with `@ast_template` for hygienic variable generation
3. Use `@structure_template` with manual AST construction for cases requiring dynamic variable names as strings
4. Combine both approaches in your structure templates for maximum flexibility
5. Keep templates simple and focused on one specific pattern

## Examples

### Simple Print Template
```python
@ast_template
def print_template(message):
    print(message)

@structure_template
def print_structure(msg: str):
    return print_template.apply(message=msg)
```

### Function Definition Template
```python
@ast_template
def function_template():
    def process(data):
        result = data * 2
        return result

@structure_template
def function_structure():
    return function_template.apply()
```

### Conditional Template
```python
@ast_template
def conditional_template(value):
    if value > 0:
        print("Positive")
    else:
        print("Non-positive")

@structure_template
def conditional_structure(check_value):
    return conditional_template.apply(value=check_value)
```

## Integration with Existing System

The `@ast_template` decorator works seamlessly with the existing `@structure_template` and `@macro_template` decorators:

1. Define templates with `@ast_template`
2. Use them in `@structure_template` functions via the `apply()` method
3. Call structure templates from `@macro_template` functions as usual

This layered approach maintains the separation of concerns while providing a more elegant way to define AST patterns.