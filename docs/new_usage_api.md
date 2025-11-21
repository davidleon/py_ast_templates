# py_ast_templates Usage API Documentation (Updated)

This document provides an overview of how to use the `py_ast_templates` library to define and apply $\text{AST}$ macros, incorporating the new structural generation features including the `ast_template` decorator.

## Important Note on Imports

For convenience and to avoid common import errors, all core components like `macro_template`, `ast_template`, `structure_template`, `QUASI_QUOTE_BLOCK`, and `quasi_quote_literal` are re-exported at the top level of the `py_ast_templates` package.

**Recommended Import Style:**

```python
from py_ast_templates import (
    macro_template,
    macro_template_class,
    ast_template,
    structure_template,
    QUASI_QUOTE_BLOCK,
    quasi_quote_literal,
    # ... other re-exported components as needed
)
```

**Avoid importing directly from submodules** (e.g., `from py_ast_templates.core import ast_template`) unless you have a specific reason to do so, as this can lead to confusion and incorrect paths for re-exported symbols.

## 1\. Defining a Macro Template & Local State (Logic Layer)

Macro logic can be defined using simple functions (`@macro_template`) or stateful classes (`@macro_template_class`) for more complex, multi-step $\text{AST}$ generation.

### 1.1. Simple Macro Function (`@macro_template`)

The `@macro_template` decorator registers a Python function as the macro entry point. Its body is executed at compile-time as a logic block. To generate and collect AST nodes, all `QUASI_QUOTE_BLOCK` calls must be placed inside an `AST_ACCUMULATOR_BLOCK`.

### 1.2. Stateful Macro Class (`@macro_template_class`) 🛠️

The `@macro_template_class` decorator marks a class used to organize macro logic and manage local, non-hygienic state.

**Role:** The class instance (`builder`) is created and consumed entirely within the scope of a single `@macro_template` function. Instance variables like `self.filters` are used to accumulate configuration or data that informs the final $\text{AST}$ structure.

**Example:**

```python
from py_ast_templates import macro_template, macro_template_class, QUASI_QUOTE_BLOCK, ast_template, structure_template

# Assumed utility function for generating complex AST fragments
@structure_template
def finalize_query(filters):
    # Logic to emit AST based on the accumulated filters list
    # ... emits a list of AST nodes ...
    pass

@macro_template_class
class QueryBuilder:
    def __init__(self, table_name):
        # Non-Hygienic State Storage
        self.table = table_name
        self.filters = []

    def add_filter(self, filter_string):
        self.filters.append(filter_string)
        # This method runs immediately and produces no AST output.
        
    def get_output(self):
        # The method that contains the final structure-defining function is emitted.
        return finalize_query(self.filters)


@macro_template
def generate_query_macro():
    # Instantiation is Phase 1 (Macro Logic).
    builder = QueryBuilder(table_name="users")
    
    # Calls to instance methods modify the shared state.
    builder.add_filter("is_active=True")
    builder.add_filter("country='US'")
    
    # AST Emission: The final method call returns a list of AST nodes from finalize_query 
    # which is spliced into the main accumulator.
    with QUASI_QUOTE_BLOCK(builder.get_output()):
        pass
```

-----

## 2\. Defining a Structure Template (Structural Generation Layer)

The `@structure_template` decorator is the key feature for simplifying the generation of complex control-flow $\text{AST}$ nodes.

### `py_ast_templates.core.structure_template` (NEW)

The `@structure_template` decorator registers a function whose execution is **internally wrapped** to capture all $\text{AST}$ nodes emitted by `QUASI_QUOTE_BLOCK` calls within its body into a **temporary, local accumulator**. The function must then **return the final list of collected $\text{AST}$ nodes** for external splicing.

**Example:**

```python
from py_ast_templates import structure_template, ast_template, QUASI_QUOTE_BLOCK # All re-exported at top-level

# Example AST template for common patterns
@ast_template
def conditional_print_template(condition, message):
    if condition:
        print(message)

@structure_template
def make_conditional_block(threshold):
    # This logic executes at compile-time.
    # The QUASI_QUOTE_BLOCK calls here are captured locally.
    
    # Use standard Python control flow (if/else) to decide which AST to generate
    if threshold > 20:
        with QUASI_QUOTE_BLOCK():
            # This complex structure is captured as a list of AST nodes.
            if __temp_var__ is None: # Hygienic variables can be used here
                print("Threshold exceeded 20!")
            else:
                __temp_var__.log("Warning")
    else:
        # Use the AST template for common patterns
        ast_nodes = conditional_print_template.apply(condition=True, message="Threshold is low.")
        QUASI_QUOTE_BLOCK(ast_nodes)
            
    # The decorator wrapper ensures the collected list of AST nodes is returned.
    # No explicit return needed for the AST nodes.
```

### `py_ast_templates.core.ast_template` (NEW)

The `@ast_template` decorator captures a function's body as an AST template that can be instantiated with specific values. This provides an elegant way to define AST patterns using natural Python syntax instead of manual AST construction.

**Example:**

```python
from py_ast_templates import ast_template, structure_template, QUASI_QUOTE_BLOCK # All re-exported at top-level

# Define AST template
@ast_template
def print_template(message):
    print(message)

# Use in structure templates with direct call syntax (as envisioned)
@structure_template
def print_structure(msg: str):
    # Direct call syntax - more elegant and intuitive
    return print_template(msg)

# Or use the explicit apply method
@structure_template
def print_structure_explicit(msg: str):
    return print_template.apply(message=msg)
```

**Key Features:**
*   **Natural Syntax**: Write Python code naturally instead of constructing AST nodes manually
*   **Direct Call**: Templates can be called directly like functions: `template(args)`
*   **Explicit Apply**: Or use the explicit `apply()` method: `template.apply(args)`
*   **Parameter Substitution**: Template parameters are replaced with actual values when applied
*   **Gensym Support**: Works seamlessly with `gensym` symbols for hygienic variable generation
*   **Reusability**: Templates can be applied multiple times with different parameters
*   **Integration**: Works seamlessly with `@structure_template` and `@macro_template`

**Limitations:**
*   String-based dynamic variable names (e.g., when the variable identifier is passed as a string) still require manual AST construction
*   Complex parameter substitution patterns may require special handling

**Usage Patterns:**
1. Define templates with `@ast_template`
2. Use `gensym` for hygienic variable generation when needed
3. Use templates in `@structure_template` functions via direct call or `apply()` method
4. Call structure templates from `@macro_template` functions as usual

**Example with Gensym:**
```python
from py_ast_templates import ast_template, structure_template, gensym

@ast_template
def assignment_template(var_name, value):
    var_name = value

@structure_template
def hygienic_assignment_structure(value):
    # Create a gensym variable for hygiene
    temp_var = gensym("temp")
    # Use it in the template - it will be properly substituted
    return assignment_template(temp_var, value)

@macro_template
def hygienic_builder(initial_value: Placeholder[int]):
    with AST_ACCUMULATOR_BLOCK():
        assign_nodes = hygienic_assignment_structure(initial_value * 2)
        QUASI_QUOTE_BLOCK(assign_nodes)
```

-----

## 3\. AST Quoting: The `quasi_quote_literal` Feature 📝

The `quasi_quote_literal` construct provides a direct way to capture code as $\text{AST}$ data, bypassing runtime introspection issues, especially for nested functions.

### `py_ast_templates.core.quasi_quote_literal` (NEW)

The `quasi_quote_literal` context manager forces the $\text{MacroExpander}$ to treat the enclosed code block as raw source code for $\text{AST}$ parsing, rather than executing it. The parsed $\text{AST}$ nodes are then assigned to the target variable.

**Example:**

```python
import ast
from py_ast_templates import macro_template, quasi_quote_literal, QUASI_QUOTE_BLOCK

@macro_template
def my_macro_with_quoted_code():
    # Capture the AST of the nested function directly
    with quasi_quote_literal(nested_func_ast_nodes):
        def _nested_helper(arg1, arg2):
            result = arg1 + arg2
            return result

    # nested_func_ast_nodes is now a list of AST nodes representing `_nested_helper`
    # This list can be spliced into the main AST accumulator.
    QUASI_QUOTE_BLOCK(nested_func_ast_nodes)

    # You can also capture other AST fragments
    with quasi_quote_literal(expression_ast):
        1 + 2 * 3

    # expression_ast will contain the AST for `1 + 2 * 3`
    QUASI_QUOTE_BLOCK(expression_ast)
```

**Role:**
*   **Eliminates `inspect.getsource()`:** Solves the problem of unreliable source code retrieval for nested functions by capturing $\text{AST}$ directly from the source text.
*   **Compile-time $\text{AST}$ Assignment:** The $\text{MacroExpander}$ processes `quasi_quote_literal` blocks *before* Python execution, assigning the parsed $\text{AST}$ to the specified variable.
*   **Explicit Code-as-Data:** Provides a clear, explicit mechanism for macro authors to treat code as data for generation.

-----

## 4\. Applying a Macro Template (Transformer)

The `TemplateASTTransformer` remains the core class for applying the transformation.

### `py_ast_templates.transformer.TemplateASTTransformer` (Unchanged)

This class is responsible for running the registered macro template and transforming its $\text{AST}$ into a new, generated $\text{AST}$. The execution process handles running the `@macro_template` function, which in turn calls any `@structure_template` functions, ensuring all generated fragments are correctly spliced into the final output.

**Constructor and Method:** Unchanged.

```python
# Example Usage (Same as before, but the template internally uses @structure_template)
from py_ast_templates.transformer import TemplateASTTransformer

user_args = {'arg1': 15}

transformer = TemplateASTTransformer(
    template_name='my_complex_macro',
    user_args=user_args
)

generated_ast = transformer.transform()
# The generated_ast now contains the AST for the 'if' block inserted by the macro.
```

-----

## 5\. Compiling and Executing Generated Code

The `py_ast_templates.compiler` module remains unchanged, providing standard utilities to compile and execute the transformed $\text{AST}$.

  * `py_ast_templates.compiler.compile_ast`
  * `py_ast_templates.compiler.exec_ast`
