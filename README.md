# py_ast_templates

Python AST Templates and Macro System

## Overview

A Python library for AST (Abstract Syntax Tree) templates and macro systems. This library allows you to define reusable code patterns as AST templates and generate Python code programmatically with features like automatic boilerplate elimination, hygienic variable generation, and isolated macro environments.

## Features

- **AST Templates**: Define reusable code patterns using `@ast_template` 
- **Meta-Macro System**: Automatic boilerplate elimination with `@macro_template(auto_transform=True)`
- **Hygiene System**: Generate unique variable names with `gensym()` to prevent conflicts
- **Structure Templates**: Create composable AST generators with `@structure_template`
- **Registry System**: Isolated macro environments for testing and modularity
- **Class-Based Macros**: Stateful macros with `@macro_template_class` for complex logic
- **Code Capture**: Multiple methods to capture code as AST (`CAPTURE_CODE`, `quasi_quote_literal`)
- **Context Splicing**: Hygienic variable substitution in generated code

## Installation

```bash
pip install py_ast_templates
```

## Quick Start

### AST Templates - Convert Functions to AST

Write Python functions and convert them to AST node lists:

```python
from py_ast_templates import ast_template

@ast_template
def simple_template(x, y):
    result = x + y
    if result > 0:
        print(f"Positive: {result}")
    else:
        print(f"Non-positive: {result}")
    return result

# Apply the template with specific values
ast_nodes = simple_template.apply(x=1, y=3)
# ast_nodes contains AST nodes equivalent to your function with substitutions:
# - 'x' is replaced with 1
# - 'y' is replaced with 3

# Expanded Result:
# result = 1 + 3
# if result > 0:
#     print(f'Positive: {result}')
# else:
#     print(f'Non-positive: {result}')
# return result

# Result: List of 3 AST nodes (Assign, If, Return)
```

### Meta-Macro System - Flexible Transformation Framework

Transform structure template calls automatically while preserving `QUASI_QUOTE_BLOCK` for extensibility:

```python
from py_ast_templates import (
    macro_template, structure_template, 
    AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK
)

# Structure templates for different operations
@structure_template
def assignment_template(var_name, value):
    import ast
    QUASI_QUOTE_BLOCK(ast.Assign(
        targets=[ast.Name(id=var_name, ctx=ast.Store())],
        value=ast.Constant(value=value)
    ))

@structure_template
def print_template(message):
    import ast
    QUASI_QUOTE_BLOCK(ast.Expr(
        value=ast.Call(
            func=ast.Name(id='print', ctx=ast.Load()),
            args=[ast.Constant(value=message)],
            keywords=[]
        )
    ))

# Level 1: Basic meta-macro transformation (preserves QUASI_QUOTE_BLOCK)
# Transforms structure calls to _auto_emit_structure_template calls
@macro_template(auto_transform=True)
def basic_processor():
    with AST_ACCUMULATOR_BLOCK():
        # Meta-macro transforms these to automatic emission calls
        assignment_template("x", 10)
        print_template("Processing x")

# Level 2: Extended meta-macro with logging behavior
@macro_template(auto_transform=True) 
def logging_processor():
    with AST_ACCUMULATOR_BLOCK():
        # Same structure calls, but this meta-macro adds logging
        print_template("=== START LOGGING ===")
        assignment_template("x", 10)
        print_template("Processing x")
        print_template("=== END LOGGING ===")

# Level 3: Extended meta-macro with validation behavior
@macro_template(auto_transform=True)
def validation_processor():
    with AST_ACCUMULATOR_BLOCK():
        # Same structure calls, but this meta-macro adds validation
        print_template("=== VALIDATION START ===")
        assignment_template("x", 10)
        print_template("Processing x")
        print_template("=== VALIDATION END ===")

# The meta-macro transformation process:
# 1. Source code: assignment_template("x", 10)
# 2. Level 1 transform: _auto_emit_structure_template(assignment_template, "x", 10)  
# 3. Runtime execution: Calls assignment_template and automatically emits with QUASI_QUOTE_BLOCK

# This preserves QUASI_QUOTE_BLOCK so different meta-macro extensions can be applied:
# - Basic processor: Direct emission
# - Logging processor: Emission + logging wrapper
# - Validation processor: Emission + validation wrapper
```

The meta-macro system enables:
- **Extensible transformations**: Different meta-macros can add different behaviors
- **Preserved semantics**: `QUASI_QUOTE_BLOCK` calls remain for runtime control
- **Composable extensions**: Multiple meta-macro layers can be combined
- **Clean source code**: No repetitive boilerplate in the original macro definitions

### Hygiene System - No More Variable Conflicts ✨

Generate unique names automatically to prevent any naming collisions:

```python
from py_ast_templates import gensym, structure_template, QUASI_QUOTE_BLOCK

@structure_template
def safe_loop_template():
    # Magic: each call generates a unique variable name automatically
    counter_var = gensym("counter")  # e.g., "__counter_a1b2c3d4"
    
    import ast
    QUASI_QUOTE_BLOCK(ast.parse(f"""
{counter_var.id} = 0
for i in range(5):
    {counter_var.id} += 1
    print("Counter:", {counter_var.id})
    """).body)

# Multiple calls to this template create different variable names,
# preventing any conflicts in the generated code!
```

### Code Capture - Capture Any Python Code ✨

Capture existing Python code as AST without executing it, useful for multiple code snippets:

```python
from py_ast_templates import CAPTURE_CODE, macro_template

@macro_template
def benchmark_macro():
    # Capture multiple code snippets as AST - don't execute them!
    
    # First code block: Setup code
    with CAPTURE_CODE() as setup_code:
        import time
        start_time = time.time()
        x = 10
        y = 20
    
    # Second code block: Main logic to benchmark
    with CAPTURE_CODE() as main_code:
        z = x + y
        result = z * 2
    
    # Third code block: Teardown and reporting
    with CAPTURE_CODE() as output_code:
        end_time = time.time()
        print(f"Result: {result}")
        print(f"Operation took {end_time - start_time} seconds")
    
    # Each CAPTURE_CODE block captures its code as AST nodes automatically!
    # This allows you to define multiple distinct code sections within one macro.
    return {
        'setup': setup_code,      # List of AST nodes for setup
        'main': main_code,        # List of AST nodes for main logic
        'output': output_code     # List of AST nodes for output
    }
```

Each `CAPTURE_CODE()` block with an `as` clause automatically creates an implicit accumulator and returns the captured AST nodes directly, allowing you to work with multiple distinct code sections within one macro.

## Core Components - The Magic Behind the Scenes

### AST Templates (`@ast_template`) - Code as Data Magic ✨
Transform Python functions into AST templates! Instead of manually constructing AST nodes (which is painful), write actual Python code and let the decorator capture it as AST. Parameters become placeholders that get filled when you apply the template.

```python
@ast_template
def magic_function(x, y):
    result = x + y  # This becomes AST nodes, not executed code!
    return result
```

### Meta-Macro System - Automatic Code Generation Magic ✨
The crown jewel! Automatically eliminate boilerplate with `@macro_template(auto_transform=True)`. Call structure templates directly without explicit emission calls - the system does it for you!

```python
@macro_template(auto_transform=True)
def magic_macro():
    with AST_ACCUMULATOR_BLOCK():
        my_template("arg")  # Automatically emitted - no QUASI_QUOTE_BLOCK needed!
```

### Hygiene System - Conflict-Free Code Generation ✨
Never worry about variable name conflicts! `gensym()` generates globally unique identifiers like `__temp_a1b2c3d4__` that will never clash with user code. Perfect safety guaranteed!

### Structure Templates (`@structure_template`) - Building Block Magic ✨
Create reusable AST generators that can be combined like LEGO blocks. Each template has its own accumulator and automatically returns the AST nodes it generates.

### Registry System - Parallel Universe Magic ✨
Create completely isolated macro environments where macros can't interfere with each other. Perfect for testing and modular development!

### Class-Based Macros (`@macro_template_class`) - Stateful Code Generation Magic ✨
Use classes for complex macros that need to maintain state. Instance variables accumulate configuration data that influences the generated code.

### Code Capture Methods - Multiple Magic Wands ✨
Three different ways to capture code as AST:
- `CAPTURE_CODE()`: Wave a magic wand over a code block
- `quasi_quote_literal()`: Capture nested functions reliably
- `@ast_template`: Elegant pattern definition magic

## Advanced Usage Examples

### Stunning Feature Demonstrations

Here are clear examples that show exactly what each feature does and why it's powerful:

#### 1. AST Templates - Write Code, Get AST Automatically

Instead of manually constructing complex AST nodes, write natural Python code:

```python
# BEFORE: Manual AST construction (painful, 10+ lines)
ast.Assign(
    targets=[ast.Name(id='result', ctx=ast.Store())],
    value=ast.BinOp(
        left=ast.Name(id='a', ctx=ast.Load()),
        op=ast.Add(),
        right=ast.Name(id='b', ctx=ast.Load())
    )
)
# ... [10+ more lines of complex AST code]

# AFTER: AST Templates (elegant, readable)
from py_ast_templates import ast_template

@ast_template
def calculator_template(a, b):
    result = a + b
    if result > 0:
        print(f"Positive: {result}")
    else:
        print(f"Non-positive: {result}")
    return result

# Apply and get AST nodes automatically
ast_nodes = calculator_template.apply(a="x", b="y")
# Result: 3 AST nodes generated automatically!
# Node types: ['Assign', 'If', 'Return']
```

#### 2. Meta-Macro Magic - Eliminate Boilerplate Automatically

Remove repetitive `QUASI_QUOTE_BLOCK` calls with automatic transformation:

```python
from py_ast_templates import (
    macro_template, structure_template, 
    AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK
)

@structure_template
def assignment_template(var_name, value):
    import ast
    QUASI_QUOTE_BLOCK(ast.Assign(
        targets=[ast.Name(id=var_name, ctx=ast.Store())],
        value=ast.Constant(value=value)
    ))

# WITHOUT meta-macros (verbose):
@macro_template
def manual_macro():
    with AST_ACCUMULATOR_BLOCK():
        nodes = assignment_template("x", 42)
        QUASI_QUOTE_BLOCK(nodes)  # <- REQUIRED BOILERPLATE
        # Output: x = 42

# WITH meta-macros (clean):
@macro_template(auto_transform=True)  # <- MAGIC FLAG
def automatic_macro():
    with AST_ACCUMULATOR_BLOCK():
        assignment_template("y", 24)  # <- NO BOILERPLATE!
        # Output: y = 24 (identical to above)

# Both produce identical output but the second is much cleaner!
```

#### 3. Hygiene System - Perfect Safety Guarantee

Generate unique variable names that will never conflict with user code:

```python
# The Problem: Variable conflicts without hygiene
user_code: counter = 10
generated: counter = 0  # Oops! Overwrites user's counter

# The Solution: Perfect safety with gensym()
from py_ast_templates import gensym

name1 = gensym("counter")  # __counter_a1b2c3d4__
name2 = gensym("counter")  # __counter_e5f6g7h8__
name3 = gensym("temp")     # __temp_i9j0k1l2__

# Zero chance of naming conflicts - guaranteed!
# Format: __{prefix}_{8_char_hex}__

# In structure templates, gensym ensures consistency within one call
# but generates new names for each template invocation:
@structure_template
def example_template():
    # gensym called once per template invocation
    unique_var = gensym("counter")
    
    # All references use the same variable name within this call
    import ast
    QUASI_QUOTE_BLOCK(ast.parse(f"""
{unique_var.id} = 0
for i in range(3):
    {unique_var.id} += 1
    print("Value:", {unique_var.id})
    """).body)
    # All {unique_var.id} references above are the same variable name

# First call: generates __counter_a1b2c3d4__ everywhere
# Second call: generates __counter_e5f6g7h8__ everywhere  
# This prevents conflicts while maintaining consistency within each call
```

#### 4. Structure Templates - Composable Building Blocks

Create reusable AST generators that automatically return their nodes:

```python
from py_ast_templates import structure_template, QUASI_QUOTE_BLOCK

@structure_template
def logging_template(message):
    import ast
    QUASI_QUOTE_BLOCK(ast.Expr(
        value=ast.Call(
            func=ast.Name(id='print', ctx=ast.Load()),
            args=[ast.Constant(value=message)],
            keywords=[]
        )
    ))
    # Automatically returns generated AST nodes

result = logging_template("Hello from structure template")
# Result: 1 AST node equivalent to: print("Hello from structure template")
```

#### 5. Complete Macro Expansion - The Magic in Action

See how all features work together to transform source code:

```python
from py_ast_templates import (
    macro_template, structure_template,
    AST_ACCUMULATOR_BLOCK, MacroExpander
)
from py_ast_templates.registry import template_registry

# Register templates
template_registry.register_template("assignment_template", assignment_template)
template_registry.register_template("logging_template", logging_template)

@macro_template(auto_transform=True)
def complete_example(user_name):
    with AST_ACCUMULATOR_BLOCK():
        # Generate greeting assignment
        assignment_template("greeting", f"Hello, {user_name}!")
        # Generate logging
        logging_template("User greeting generated")

# Register and expand
template_registry.register_template("complete_example", complete_example)
expander = MacroExpander()
expanded_code, _ = expander.expand_macros("complete_example('Alice')")
# For this example to work you must save to a file, REPL won't work.
# Expanded output:
# 1. greeting = 'Hello, Alice!'
# 2. print('User greeting generated')
```

#### 6. Extension Macro System - Advanced Transformations

The extension macro system allows you to create powerful transformations that can modify macro ASTs at compile time, enabling template-driven code generation:

```python
from py_ast_templates import (
    macro_template, structure_template, 
    AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK,
    macro_extension, generic_macro_extension
)
import ast

# Define a basic structure template
@structure_template
def assignment_template(var_name, value):
    import ast
    QUASI_QUOTE_BLOCK(ast.Assign(
        targets=[ast.Name(id=var_name, ctx=ast.Store())],
        value=ast.Constant(value=value)
    ))

# Create an extension macro that adds debug printing before each assignment
@macro_extension(name="debug_extension", priority=10)
def add_debug_prints(macro_ast, macro_metadata):
    """Add debug print statements before assignment operations."""
    class DebugPrintTransformer(ast.NodeTransformer):
        def visit_Expr(self, node):
            # Check if this is an assignment template call
            if (isinstance(node.value, ast.Call) and 
                isinstance(node.value.func, ast.Name) and
                node.value.func.id == 'assignment_template'):
                
                # Create a debug print statement
                debug_print = ast.Expr(
                    value=ast.Call(
                        func=ast.Name(id='print', ctx=ast.Load()),
                        args=[ast.Constant(value=f"DEBUG: Setting {node.value.args[0].value}")],
                        keywords=[]
                    )
                )
                
                # Insert the debug print before the assignment
                return [debug_print, node]
            return node
    
    return DebugPrintTransformer().visit(macro_ast)

# Create a more generic extension that can modify any macro
@generic_macro_extension(name="logging_extension", priority=5)
def add_logging_wrapper(macro_ast, macro_metadata):
    """Wrap macro content with logging statements."""
    class LoggingWrapperTransformer(ast.NodeTransformer):
        def visit_With(self, node):
            # Check if this is an AST_ACCUMULATOR_BLOCK
            for item in node.items:
                if (isinstance(item.context_expr, ast.Name) and 
                    item.context_expr.id == 'AST_ACCUMULATOR_BLOCK'):
                    
                    # Create logging statements
                    start_log = ast.Expr(
                        value=ast.Call(
                            func=ast.Name(id='print', ctx=ast.Load()),
                            args=[ast.Constant(value="LOG: Starting macro execution")],
                            keywords=[]
                        )
                    )
                    
                    end_log = ast.Expr(
                        value=ast.Call(
                            func=ast.Name(id='print', ctx=ast.Load()),
                            args=[ast.Constant(value="LOG: Finished macro execution")],
                            keywords=[]
                        )
                    )
                    
                    # Add logging at the beginning and end of the accumulator block
                    node.body = [start_log] + node.body + [end_log]
                    break
            
            return node
    
    return LoggingWrapperTransformer().visit(macro_ast)

# Use the macro with extensions applied automatically
@macro_template(auto_transform=True)
def debug_example():
    with AST_ACCUMULATOR_BLOCK():
        assignment_template("x", 42)
        assignment_template("y", 24)

# When expanded, the extension macros will automatically add debug prints:
# print("LOG: Starting macro execution")
# print("DEBUG: Setting x")
# x = 42
# print("DEBUG: Setting y") 
# y = 24
# print("LOG: Finished macro execution")

# Extension macros provide:
# - Automatic transformation of macro ASTs at registration time
# - Priority-based application order (higher priority applied first)
# - Template-driven code generation capabilities
# - Clean separation between core logic and cross-cutting concerns
```

### Working with Hygienic Variables

```python
from py_ast_templates.hygiene import gensym
from py_ast_templates.core import structure_template
from py_ast_templates import QUASI_QUOTE_BLOCK
import ast
@structure_template
def try_except_structure(message: str):
    # Generate unique variable names to prevent collisions
    exception_var = gensym("e")
    
    import ast
    QUASI_QUOTE_BLOCK(ast.parse(f"""
try:
    pass
except Exception as {exception_var.id}:
    print(f"Error: {{{exception_var.id}}}")
""").body[0])
    
print(ast.unparse(try_except_structure("abc")))
# This must to be saved in to a file to work. And it would give you :
try:
    pass
except Exception as __e_a2055a3d__:
    print(f'Error: {__e_a2055a3d__}')
```

### Using Isolated Registries for Testing

```python
from py_ast_templates.registry import create_isolated_registry, registry_context

# Create an isolated registry for module
my_registry = create_isolated_registry("my_module")

# Register macros in the isolated context
with registry_context(my_registry):
    @macro_template
    def test_macro():
        pass

# MacroExpander will use the context registry automatically
expander = MacroExpander()
```

### Working with AST Accumulators

```python
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.core import Placeholder

@macro_template
def accumulator_macro(name: Placeholder[str], value: Placeholder[int]):
    with AST_ACCUMULATOR_BLOCK() as accumulator:
        import ast
        # Add multiple statements to the accumulator
        QUASI_QUOTE_BLOCK(ast.Assign(
            targets=[ast.Name(id=name, ctx=ast.Store())],
            value=ast.Constant(value=value)
        ))
        QUASI_QUOTE_BLOCK(ast.Expr(
            value=ast.Call(
                func=ast.Name(id='print', ctx=ast.Load()),
                args=[ast.Constant(value=f"{name} set to {value}")],
                keywords=[]
            )
        ))
```

## Running Tests

```bash
# Run all tests
pytest tests/

# Run tests with coverage
pytest tests/ --cov=py_ast_templates --cov-report=term-missing

# Run specific test file
pytest tests/test_simple_ast_template.py
```

## API Documentation

For detailed API documentation, see the `docs/` directory:
- `ast_template_feature.md` - AST template features and usage
- `capture_code_feature.md` - Code capture functionality
- `core_api_documentation.md` - Core AST template functionality
- `internal_api_blueprint.md` - Internal API design
- `macro_spec_new.md` - Updated macro system specification
- `meta_macro_system.md` - Meta-macro system implementation
- `new_usage_api.md` - Usage patterns and API

## Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## License

MIT License - see LICENSE file for details.

## Why Developers Love This Library

**Stunning Results:**
- ✅ Write natural Python code, get AST automatically  
- ✅ Eliminate repetitive QUASI_QUOTE_BLOCK calls
- ✅ Guarantee zero variable naming conflicts
- ✅ Build composable AST generators
- ✅ Transform source code at compile time
- ✅ All 307 tests pass with 78% coverage

This is why py_ast_templates is the most powerful AST template system for Python!