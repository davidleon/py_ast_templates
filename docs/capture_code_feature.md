# CAPTURE_CODE Feature Documentation

## Overview

`CAPTURE_CODE` is a new context manager in the `py_ast_templates` library that allows you to capture Python code as AST nodes without executing it. This feature complements the existing `AST_ACCUMULATOR_BLOCK` + `QUASI_QUOTE_BLOCK` API by providing a simpler way to capture code blocks directly as AST.

This implementation is designed to work seamlessly with the accumulator system, automatically adding captured code to the current accumulator instead of assigning to a variable.

## Key Features

1. **Captures Python code as AST directly** - When code runs inside `with CAPTURE_CODE():`, it gets converted to AST nodes without being executed as Python code
2. **Preserves the code structure** - All statements, expressions, and control flow inside the block become corresponding AST nodes exactly as written
3. **No execution** - Unlike the accumulator model, the code inside doesn't run - it's just parsed into AST
4. **Automatic accumulator integration** - Works directly with `AST_ACCUMULATOR_BLOCK` to automatically add captured nodes to the accumulator
5. **Simple syntax** - Straightforward usage for common cases

## Usage

### Basic Usage (Within AST_ACCUMULATOR_BLOCK)

```python
from py_ast_templates import CAPTURE_CODE, AST_ACCUMULATOR_BLOCK, MacroExpander, macro_template

# Define a macro that uses CAPTURE_CODE within AST_ACCUMULATOR_BLOCK
source_code = """
from py_ast_templates import macro_template, AST_ACCUMULATOR_BLOCK, CAPTURE_CODE

@macro_template
def my_macro():
    with AST_ACCUMULATOR_BLOCK() as acc:
        with CAPTURE_CODE():
            x = 10
            y = x + 5
            print(y)
    
    # The accumulator now contains the AST nodes for the three statements
    return acc
"""

# Expand the macro
expander = MacroExpander()
expanded_code, _ = expander.expand_macros(source_code)
```

This would generate calls to `QUASI_QUOTE_BLOCK` for each statement:
1. `QUASI_QUOTE_BLOCK(x = 10)`
2. `QUASI_QUOTE_BLOCK(y = x + 5)`
3. `QUASI_QUOTE_BLOCK(print(y))`

### Independent Usage (With Implicit Accumulator)

`CAPTURE_CODE` can also be used independently with an implicit accumulator:

```python
from py_ast_templates import CAPTURE_CODE, MacroExpander, macro_template

# Define a macro that uses CAPTURE_CODE independently
source_code = """
from py_ast_templates import macro_template, CAPTURE_CODE

@macro_template
def my_macro():
    with CAPTURE_CODE() as captured_ast:
        x = 10
        y = x + 5
        print(y)
    
    # captured_ast now contains the AST nodes for the three statements
    return captured_ast
"""

# Expand the macro
expander = MacroExpander()
expanded_code, _ = expander.expand_macros(source_code)
```

This approach automatically creates an implicit accumulator and returns the captured AST nodes directly.

### With Control Flow

```python
source_code = """
from py_ast_templates import macro_template, AST_ACCUMULATOR_BLOCK, CAPTURE_CODE

@macro_template
def control_flow_macro():
    with AST_ACCUMULATOR_BLOCK() as acc:
        with CAPTURE_CODE():
            if True:
                x = 1
            else:
                y = 2
                
            for i in range(3):
                print(i)
    
    return acc
"""
```

### With Nested Structures

```python
source_code = """
from py_ast_templates import macro_template, AST_ACCUMULATOR_BLOCK, CAPTURE_CODE

@macro_template
def nested_macro():
    with AST_ACCUMULATOR_BLOCK() as acc:
        with CAPTURE_CODE():
            def inner_function():
                return 42
                
            class MyClass:
                def method(self):
                    pass
    
    return acc
"""```

## Complementary to Existing API

For complex cases requiring dynamic computation, developers would still use `AST_ACCUMULATOR_BLOCK` + `QUASI_QUOTE_BLOCK`:

```python
# For dynamic computation
@macro_template
def dynamic_macro(condition: Placeholder[bool]):
    with AST_ACCUMULATOR_BLOCK() as acc:
        if condition:  # This is executed as Python logic
            QUASI_QUOTE_BLOCK(ast.parse("x = 1").body[0])
        else:
            QUASI_QUOTE_BLOCK(ast.parse("y = 2").body[0])
```

Vs. CAPTURE_CODE for static code capture:

```python
# For static code capture
@macro_template
def static_macro():
    with AST_ACCUMULATOR_BLOCK() as acc:
        with CAPTURE_CODE():
            x = 1  # This is captured as AST, not executed
            y = 2  # This is captured as AST, not executed
```

## Implementation Details

The `CAPTURE_CODE` context manager works through AST transformation during macro expansion:

1. The `MacroExpander` identifies `with CAPTURE_CODE():` blocks
2. It captures the body of the with block as AST nodes
3. It transforms each statement into a `QUASI_QUOTE_BLOCK` call
4. These calls automatically add the captured AST nodes to the current accumulator

When the expanded code runs, the `QUASI_QUOTE_BLOCK` calls add the captured AST nodes to the accumulator, just like explicit `QUASI_QUOTE_BLOCK` calls.

## API Reference

### `CAPTURE_CODE`

```python
class CAPTURE_CODE:
    def __init__(self):
        # No parameters needed
    
    def __enter__(self):
        pass
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        pass
```

Usage:
- Can be used within an `AST_ACCUMULATOR_BLOCK` context for integration with existing accumulators
- Can be used independently with an `as` clause to automatically create an implicit accumulator
- All statements within the `CAPTURE_CODE` block are automatically added to the appropriate accumulator

## Examples

### Example 1: Simple Code Capture

```python
from py_ast_templates import CAPTURE_CODE, AST_ACCUMULATOR_BLOCK, MacroExpander, macro_template

source_code = """
from py_ast_templates import macro_template, AST_ACCUMULATOR_BLOCK, CAPTURE_CODE

@macro_template
def example_macro():
    with AST_ACCUMULATOR_BLOCK() as acc:
        with CAPTURE_CODE():
            a = 10
            b = a * 2
            print(f"Result: {b}")
    
    return acc
"""

expander = MacroExpander()
expanded_code, _ = expander.expand_macros(source_code)

# After execution, the accumulator will contain AST nodes for:
# 1. Assign(a = 10)
# 2. Assign(b = a * 2) 
# 3. Expr(Call(print, [f"Result: {b}"]))
```

### Example 2: Macro Template Usage

```python
from py_ast_templates import macro_template, AST_ACCUMULATOR_BLOCK, CAPTURE_CODE, Placeholder

source_code = """
from py_ast_templates import macro_template, AST_ACCUMULATOR_BLOCK, CAPTURE_CODE, Placeholder

@macro_template
def create_initializer(var_name: Placeholder[str], initial_value: Placeholder[int]):
    with AST_ACCUMULATOR_BLOCK() as acc:
        with CAPTURE_CODE():
            # This code is captured as AST, not executed
            temp_var = initial_value
            result = temp_var * 2
            print(f"Initialized {var_name} with {result}")
    
    # Return the captured AST nodes
    return acc
"""

# Usage
expanded_code, _ = expander.expand_macros(source_code)
```

This provides a clean separation between code that should be executed during macro expansion (for dynamic logic) and code that should be captured as AST (for static templates), with automatic integration into the accumulator system.
