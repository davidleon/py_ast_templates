# Final PPTMS Specification: The Accumulator/Emitter Model (Updated Vision) 🚀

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

## 1. Core Components and Semantics (The Execution Layer)

The PPTMS is defined by the interaction between the scope accumulator and the explicit emission command.

| Component | Name | Role and Corrected Semantics |
| :--- | :--- | :--- |
| **Macro Scope** | **`@macro_template`** | Registers a function as a macro. Its body is run via **`exec`** as a compile-time logic block. To generate AST, calls must be made to `QUASI_QUOTE_BLOCK` from within an `AST_ACCUMULATOR_BLOCK`. The accumulator context is not available outside this block. **All static code in the macro body is discarded.** |
| **Emission Command** | **`QUASI_QUOTE_BLOCK(argument)`** | The explicit command to **emit $\text{AST}$ nodes** into the accumulator. This is the single **unquote** function. It can implicitly accept a Python function object, attempting to convert it to AST. If this conversion fails (e.g., for nested functions where `inspect.getsource()` is unreliable), a `RuntimeError` will be raised, prompting the use of `quasi_quote_literal`. |
| **Hygiene Tool** | **`gensym(prefix)`** | Returns a **`UniqueName`** object for hygienic variable substitution by the **`ContextSplicer`**. |

***

## 2. The `QUASI_QUOTE_BLOCK` ol(The Emitter) Semantic Dispatch (Simplified)

The action of the `QUASI_QUOTE_BLOCK` command is now simplified, removing the need for the complex "Structure Capture" (function call) semantic.

| `QUASI_QUOTE_BLOCK` Argument | Action / Semantic Function | Use Case |
| :--- | :--- | :--- |
| **`unique_name_obj`** | **Variable Splice:** Inserts a placeholder for a hygienic ID. | **Hygiene:** Used to bind or use a temporary variable. |
| **`list_of_nodes`** | **Fragment Splice:** Inserts a list of previously generated $\text{AST}$ nodes. | **Core Mechanism:** Used to insert the list of nodes returned by a function decorated with **`@structure_template`**. |
| **`ast.AST` node** | **Single Node Splice:** Converts and inserts a single $\text{AST}$ node object. | **Substitution:** Used when a macro generates a single $\text{AST}$ expression or statement dynamically. |
| **`function` object** | **Implicit AST Capture:** Attempts to convert the Python function object to its $\text{AST}$ representation (e.g., via `inspect.getsource()`). If successful, inserts the resulting $\text{AST}$ nodes. If `inspect.getsource()` fails (e.g., for nested functions), a `RuntimeError` is raised. | **Convenience:** For top-level functions, provides a more intuitive way to quote code. For nested functions, requires fallback to `quasi_quote_literal`. |

***

## 3. The Logic Layer: State Management Detail 🤝

The system provides dedicated structures for managing both local and global non-hygienic state.

### A. Class-Method Local State (`@macro_template_class`) ⬅️ **(The Missing Piece)**

| Concept | Role / Mechanism | Rationale |
| :--- | :--- | :--- |
| **Definition** | **`@macro_template_class`** decorates a class whose methods are used to manage state for a single $\text{AST}$ fragment generation. |
| **Scope & Life** | The class instance is **created and consumed entirely locally** within a single `@macro_template` function's execution. | **Encapsulation:** Enforces clear boundaries, ensuring the state and logic for generating one $\text{AST}$ fragment does not interfere with others. |
| **State Storage** | `self.property` | **Non-Hygienic:** Used for accumulating configuration or data (e.g., a list of column names, query filters) that informs the *structure* or *content* of the final $\text{AST}$ output. |
| **AST Output** | The **final method** (e.g., `builder.get_output()`) is called, which then uses the accumulated state to coordinate the $\text{AST}$ generation (often by calling a `@structure_template` function) and returns a list of $\text{AST}$ nodes for splicing. |

### B. Global Context (`MacroContext`)

| Concept | Role / Mechanism | Use Case |
| :--- | :--- | :--- |
| **Persistence** | Single **`MacroContext`** instance managed across the entire file's compilation. | **Cross-Macro Communication:** Provides a shared, persistent, **non-hygienic** state for the macro author. |
| **Access** | Via a utility function call (e.g., `get_global_macro_context()`) within any `@macro_template` or `@structure_template` function. | **Analysis:** Logging macro calls or defining global $\text{DSL}$ configuration that affects all macro expansions in a file. |

***

## 4. Structural Generation: The `@structure_template` Innovation 💡

This new mechanism simplifies the generation of complex control-flow $\text{AST}$ nodes.

| Component | Role and Execution | Rationale |
| :--- | :--- | :--- |
| **Structure Wrapper** | **`@structure_template`** | Wraps a Python function, executing it in a temporary context that captures all internal $\text{AST}$ emissions into a local accumulator. This is the primary mechanism for defining functions that return AST nodes. |
| **AST Output** | The wrapper ensures the collected list of $\text{AST}$ nodes is **returned** by the function call. | The returned list is passed to a top-level `QUASI_QUOTE_BLOCK`, standardizing complex structure insertion to the Fragment Splice mechanism. For nested functions, if `inspect.getsource()` fails, `quasi_quote_literal` should be used as a fallback. |

***

## 5. The Correctness Layer: `ContextSplicer` Detail 🛡️

The **`ContextSplicer`** remains the mandatory, iterative $\text{AST}$ transformer that runs until all $\text{AST}$ generation commands and $\text{UniqueName}$ references are resolved.

* **Hygiene Enforcement:** Replaces all **`UniqueName`** objects with unique identifier strings.
* **Finalization:** The $\text{MacroExpander}$ continually re-runs the `ContextSplicer` until the output contains no $\text{AST}$ generation commands, guaranteeing a clean, final $\text{AST}$.

## 5. AST Quoting: The `quasi_quote_literal` Feature 📝

The **`quasi_quote_literal`** feature (or a similar construct) serves as a dedicated escape hatch for capturing code structure as $\text{AST}$ data when implicit introspection is unreliable.

While `QUASI_QUOTE_BLOCK` will now attempt to implicitly convert Python function objects to $\text{AST}$, this relies on `inspect.getsource()`, which can be unreliable for nested functions or dynamically generated code. In such cases, `quasi_quote_literal` provides a reliable, explicit mechanism.

Here is why `quasi_quote_literal` is the necessary fallback:

***

### 1. The Purpose: Explicit $\text{AST}$ Quoting for Uninspectable Code 🛑

The function `_nested_helper` inside a `@structure_template` is intended to be a **piece of code structure** to be generated, not a live utility function to be called at compile time.

| Implicit Flow (with potential failure) | Explicit Flow with `quasi_quote_literal` (reliable fallback) |
| :--- | :--- |
| **Execution First:** `def _nested_helper(): ...` runs, creating a live Python function object. | **AST First:** `with quasi_quote_literal() as my_var: def _nested_helper(): ...` |
| **Introspection Fails:** `QUASI_QUOTE_BLOCK` tries to convert the live function object back to $\text{AST}$ using `inspect.getsource()`, which fails for nested functions, raising a `RuntimeError`. | **AST Assignment:** The $\text{MacroExpander}$ recognizes the `quasi_quote_literal` block *before* `exec`. It parses the $\text{AST}$ of the block's body (the `def _nested_helper`) and assigns the resulting list of $\text{AST}$ nodes to `my_var` via the `with ... as` construct. This ensures `my_var` is a properly defined local variable holding the captured $\text{AST}$ data. |
| **Result:** `RuntimeError` (forcing user to use `quasi_quote_literal`). | **Result:** `my_var` is a list of valid $\text{AST}$ nodes, ready for splicing. |

***

### 2. Technical Mechanism and Role of the $\text{MacroExpander}$

A `quasi_quote_literal` block forces the $\text{MacroExpander}$ to temporarily stop treating the code as executable Python and treat it as parsable text.

| Action | `QUASI_QUOTE_BLOCK(Function Object)` (Implicit) | `quasi_quote_literal` (Explicit) |
| :--- | :--- | :--- |
| **When it happens** | **After** Python execution (attempts introspection). | **Before** Python execution (during the $\text{AST}$ transformation phase). |
| **Input Data** | A live, compiled $\text{function}$ object. | The raw **$\text{AST}$ node** for the code block. |
| **Transformation** | Attempts `inspect.getsource()` on the function object. | The $\text{MacroExpander}$ rewrites the source code to assign the literal $\text{AST}$ data structure. |
| **Reliability** | **Unreliable** for nested functions (raises `RuntimeError`). | **Completely reliable** because it works on source code structure, independent of runtime compilation rules. |

In short, `quasi_quote_literal` **serves as the reliable fallback by shifting the capture phase from an unreliable runtime introspection call to a reliable source code $\text{AST}$ analysis.** It gives the macro author a dedicated, explicit escape hatch to inject code as data when implicit methods fail.

## 6. AST Quoting: The `CAPTURE_CODE` Feature 📝

The **`CAPTURE_CODE`** feature provides a simpler alternative to manually calling `QUASI_QUOTE_BLOCK` for each statement. It automatically captures all code within its block as AST nodes and adds them to the current accumulator.

| Feature | `CAPTURE_CODE` |
| :--- | :--- |
| **Purpose** | Simplifies the process of capturing multiple statements as AST nodes without manual `QUASI_QUOTE_BLOCK` calls |
| **Usage** | Used within an `AST_ACCUMULATOR_BLOCK` context: `with CAPTURE_CODE():` |
| **Behavior** | Automatically transforms each statement in the block into a `QUASI_QUOTE_BLOCK` call |
| **Integration** | Works seamlessly with the existing accumulator system |

Here's how `CAPTURE_CODE` compares to other quoting mechanisms:

| Mechanism | Usage | When to Use |
| :--- | :--- | :--- |
| **`QUASI_QUOTE_BLOCK`** | `QUASI_QUOTE_BLOCK(node)` | For explicit control over individual AST node emission |
| **`quasi_quote_literal`** | `with quasi_quote_literal("var"):` | For capturing code structure when `inspect.getsource()` is unreliable |
| **`CAPTURE_CODE`** | `with CAPTURE_CODE():` | For simple, bulk capture of multiple statements directly into the accumulator |

***

## 7. Macro Registry System 📚

The PPTMS includes a sophisticated registry system that provides module-level isolation and context management for macro templates.

### A. Registry Architecture

| Component | Description | Purpose |
| :--- | :--- | :--- |
| **Global Registry** | `template_registry` - The default registry for backward compatibility | Fallback when no specific registry is provided |
| **Isolated Registries** | Created with `create_isolated_registry(name)` | Module-specific registries for test isolation and controlled environments |
| **Context Management** | `registry_context` context manager | Automatic registry switching with thread-safe operation |

### B. Registry Usage Patterns

#### 1. Module-Level Registry Pattern (Recommended)
Each module/test file should define its own registry for complete isolation:

```python
# In each module/test file
from py_ast_templates.registry import create_isolated_registry, registry_context

# Create module-level registry
module_registry = create_isolated_registry("my_module_name")

# Register templates in module context
with registry_context(module_registry):
    @macro_template
    def my_macro_template(param):
        # Macro implementation
        pass

# MacroExpander automatically uses the module registry
expander = MacroExpander()  # Uses current context registry
```

#### 2. Explicit Registry Pattern
For cases where explicit control is needed:

```python
# Create and use registry explicitly
custom_registry = create_isolated_registry("custom")
expander = MacroExpander(macro_registry=custom_registry)
```

### C. Registry Context System

The `registry_context` context manager provides automatic registry switching:

```python
from py_ast_templates.registry import create_isolated_registry, registry_context

# Create isolated registry
my_registry = create_isolated_registry("test_context")

# All @macro_template decorators within this context
# will register in my_registry instead of the global registry
with registry_context(my_registry):
    @macro_template
    def context_macro():
        # This gets registered in my_registry
        pass
    
    # MacroExpander automatically uses the context registry
    expander = MacroExpander()  # Uses my_registry
```

### D. Benefits of the Registry System

1. **Complete Test Isolation**: Test files don't interfere with each other
2. **Explicit Dependencies**: Each module knows exactly what macros it has access to
3. **No Global Pollution**: Test templates don't pollute the global registry
4. **Thread Safety**: Context management is thread-local
5. **Backward Compatibility**: Existing code continues to work unchanged
6. **Flexible Context Management**: Easy switching between different registry contexts

## 8. Advanced Debugging and Source Mapping 🔍

You have the core components of $\text{AST}$ generation, but a complete, production-ready system requires robust debugging tools.

### 8.1. Core Debugging Components

| Feature | Description | Benefits |
| :--- | :--- | :--- |
| **Source Location Tracking** | Every AST node generated by a macro carries a `SourceReference` that points back to the original source code location. | Enables accurate error reporting and debugging. |
| **Macro Context API** | Macros have access to `__macro_context__` which provides information about where they were called from and what arguments they received. | Allows macros to make informed decisions based on their calling context. |
| **Debug Adapter Interface** | A high-level API (`MacroDebugAdapter`) provides tools for debuggers and IDEs to navigate between generated code and source code. | Enables rich debugging experiences in development tools. |

### 8.2. Source Mapping Precision

| Feature | Implementation Detail | Why it's important |
| :--- | :--- | :--- |
| **Line Number Propagation** | The system maintains precise mappings from macro template code to the final generated $\text{AST}$ nodes, preserving line number information throughout the expansion process. | When generated code throws an error, the user needs the traceback to point to the line in the **macro definition** (where the $\text{AST}$ was *emitted*), not just the generated code's line number. This is essential for a good user experience. |
| **Decorator Macro Handling** | Special handling for decorator macros ensures that source references point to the decorator line, not the decorated function line. | Correctly attributes generated code to the macro that created it, even in complex decorator scenarios. |
| **Two-Way Navigation** | The system supports mapping both from original source to generated code and from generated code back to original source. | Enables full debugging workflows including stepping through macro-generated code. |

### 8.3. Macro Expansion View

| Feature | Description | Why it's important |
| :--- | :--- | :--- |
| **Expansion Tracing** | The system can provide a detailed trace of which macros generated which code at any given location. | A developer needs a tool to inspect the $\text{AST}$ *before* and *after* each macro is applied, allowing them to see exactly what code was generated by the macro call. |
| **Debug Information Collection** | All macro expansions are recorded in a `MacroDebugInfo` object that can be queried for detailed analysis. | Provides comprehensive debugging data for tools and analysis. |
| **Code Snippet Generation** | The debug adapter can generate code snippets showing exactly what was generated by each macro. | Enables visual inspection of macro output during debugging. |

---

## 9. Advanced Macro Definition & Application ⚙️

The current system relies on a central `TemplateASTTransformer` that takes a `template_name` and `user_args`. This works, but two advanced application methods are common in powerful systems:

### A. Implicit Macro Application (Guarding/Pre-compilation)
The spec assumes macros are run via an explicit transformer call. It doesn't detail how the system might integrate into the Python import machinery to **automatically find and expand macros** on import, which is necessary to use macros in Python files without a dedicated build step.

### B. Pattern Matching and Rule-Based Rewriting
The spec defines macros as functional calls (`@macro_template` function calls). It does not include a mechanism for **rule-based macros** common in systems like Racket, where the macro is triggered not by a function call, but by recognizing a specific $\text{AST}$ **pattern** in the input code and rewriting it (e.g., rewriting `x.is_none()` into `x is None`). This is a different, often more declarative style of macro programming.

---

## 10. Handling Runtime Code References (The `ast.literal_eval` Problem) 💡

Your macro system runs code at compile-time (the $\text{MacroExpander}$ phase) and generates $\text{AST}$ for execution at run-time. The specification should explicitly address the boundary between these two phases when handling Python objects:

| Issue | Description | The Missing Feature |
| :--- | :--- | :--- |
| **Code Object Transfer** | If a macro calculates a large list or dictionary (`my_list = [1, 2, 3, 4, 5]`) at compile time and needs to embed that exact list into the generated $\text{AST}$, how does it do so? | The spec needs a utility (often called **`ast.literal_quote`** or similar) that takes a complex Python object (list, dictionary, set) and safely converts it into its equivalent, explicit $\text{AST}$ structure ($\text{ast.List}$, $\text{ast.Dict}$, etc.) for insertion. |
| **Reason:** If you just use the list in `QUASI_QUOTE_BLOCK`, the list object itself won't be in the final compiled code; only the code to *create* the list needs to be. This utility simplifies the embedding of compile-time values. |
