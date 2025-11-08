# py\_ast\_templates Internal Core Class Method Blueprint

This document provides a detailed blueprint of the internal methods within the core classes of the `py_ast_templates` library. It aims to offer a deeper understanding of the implementation details, facilitating maintenance, debugging, and further development.

## 1. File Organization Map and Recommended Imports

```
py_ast_templates/
├── core.py                 # Defines @structure_template, Placeholder, literal_quote
├── hygiene.py              # Defines UniqueName, gensym, _HygienicSubstituter
├── macro_system.py         # Defines MacroExpander, quasi_quote_literal (runtime stub)
├── quoting.py              # Defines AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK, quasi_quote_literal (context manager)
├── registry.py             # Defines TemplateMacroRegistry, @macro_template, @macro_template_class
├── transformer.py          # Defines TemplateASTTransformer, ContextSplicer
└── docs/
    ├── core_api_documentation.md
    └── internal_api_blueprint.md (This file)
```

**Note on Imports:** While components are defined in specific submodules (e.g., `core.py`, `registry.py`), they are all re-exported at the top level of the `py_ast_templates` package for ease of use. The recommended practice is to import them directly from `py_ast_templates` (e.g., `from py_ast_templates import macro_template, QUASI_QUOTE_BLOCK`).

## 2. Internal Method Functionality

### 2.1. `py_ast_templates/core.py`

#### `_pptms_qqb_internal_call(arg_node: ast.AST, accumulator: list[ast.AST], exec_globals: dict[str, Any])`
*   **Role**: Internal helper function used by the transformed `@structure_template` functions.
*   **Functionality**: This function is injected into the execution environment of a `@structure_template` decorated function. When a `QUASI_QUOTE_BLOCK` call is encountered within such a function, it's rewritten to call `_pptms_qqb_internal_call`. This helper then retrieves the actual `QUASI_QUOTE_BLOCK` function (injected by `MacroExpander`) from `exec_globals` and calls it with the `arg_node` (the AST node to be quoted) and the `accumulator` (the list where AST nodes are collected). This mechanism ensures that AST nodes are passed directly without premature Python evaluation, implementing the "AST Literal" technique.
*   **Purpose**: To bridge the transformed `@structure_template` function's `QUASI_QUOTE_BLOCK` calls to the `MacroExpander`'s AST accumulation mechanism, ensuring proper AST literal handling.

#### `literal_quote(obj: Any) -> ast.AST`
*   **Role**: Utility function.
*   **Functionality**: Converts a basic Python object (like `None`, `bool`, `int`, `float`, `str`, `list`, `tuple`, `set`, `dict`) into its equivalent `ast.AST` representation. This is essentially the reverse of `ast.literal_eval`.
*   **Purpose**: To programmatically create AST nodes for simple Python literals, useful when constructing AST dynamically.

### 2.2. `py_ast_templates/hygiene.py`

#### `_HygienicSubstituter(ast.NodeTransformer)` (Class)
*   **Role**: Internal AST transformer for hygiene.
*   **Functionality**: This `ast.NodeTransformer` is designed to replace specific `ast.Name` nodes (representing old, potentially clashing names) with a special `ast.Call` node. This `ast.Call` node acts as a placeholder for a hygienic substitution, containing the new unique name and the original context (Load, Store, Del). The actual replacement with a truly unique string happens later in `ContextSplicer`.
*   **Purpose**: To mark names for hygienic renaming during the AST transformation process, preventing name collisions.

### 2.3. `py_ast_templates/macro_system.py`

#### `MacroExpander` (Class) - Internal Methods

*   `_prepare_execution_environment(self, macro_func: Callable, user_args: Dict[str, Any]) -> Dict[str, Any]`
    *   **Role**: Prepares the global and local execution environment for a macro's Python logic.
    *   **Functionality**: Creates a dictionary (`exec_globals`) that will serve as the `globals()` for `exec()` calls. It populates this dictionary with essential modules (`ast`, `inspect`), hygiene utilities (`gensym`, `UniqueName`), macro decorators (`macro_template`, `macro_template_class`), global/local contexts, user arguments, and all currently registered macros. Crucially, it injects a custom `QUASI_QUOTE_BLOCK` function that appends to the `MacroExpander`'s `current_macro_accumulator`.
    *   **Purpose**: To provide a controlled and complete environment for executing macro logic, ensuring all necessary tools and contexts are available and `QUASI_QUOTE_BLOCK` correctly accumulates AST.

*   `_find_accumulator_block_body(self, macro_func_def: ast.FunctionDef, macro_name: str) -> List[ast.AST]`
    *   **Role**: Locates the body of the `AST_ACCUMULATOR_BLOCK` within a macro function's AST.
    *   **Functionality**: Traverses the AST of a macro function (`macro_func_def`) to find the `ast.With` statement corresponding to `AST_ACCUMULATOR_BLOCK`. It then extracts and returns the list of AST nodes that form the body of this `with` statement.
    *   **Purpose**: To isolate the section of the macro's Python logic that is responsible for generating AST, allowing it to be executed separately.

*   `_process_pre_accumulator_assignments(self, macro_func_def: ast.FunctionDef, accumulator_block_body: List[ast.AST], exec_globals: Dict[str, Any], macro_name: str)`
    *   **Role**: Processes assignments that occur *before* the `AST_ACCUMULATOR_BLOCK` in a macro function.
    *   **Functionality**: Identifies `ast.Assign` nodes that appear before the `AST_ACCUMULATOR_BLOCK`. If an assignment involves `gensym()`, it executes `gensym` and stores the resulting `UniqueName` object in `exec_globals`. For other assignments, it attempts to evaluate the assigned expression and store its value in `exec_globals`.
    *   **Purpose**: To correctly initialize hygienic variables and other Python variables that influence the AST generation logic within the `AST_ACCUMULATOR_BLOCK`.

*   `_execute_accumulator_block(self, accumulator_block_body: List[ast.AST], exec_globals: Dict[str, Any], macro_name: str)`
    *   **Role**: Executes the Python logic contained within the `AST_ACCUMULATOR_BLOCK`.
    *   **Functionality**: Compiles the list of AST statements (`accumulator_block_body`) into an executable code block and runs it using `exec()` with the prepared `exec_globals`. During this execution, any `QUASI_QUOTE_BLOCK` calls (which have been customized in `_prepare_execution_environment`) will append AST nodes to `self.current_macro_accumulator`.
    *   **Purpose**: To run the core AST generation logic of the macro and collect the resulting AST fragments.

*   `_execute_macro_logic_ast(self, registered_macro_name: str, macro_func: Callable, user_args: Dict[str, Any]) -> List[ast.AST]`
    *   **Role**: The primary internal method for executing a macro's Python logic (Phase 1 of expansion).
    *   **Functionality**: This method is called by `visit_Expr` when a macro call is detected. It first checks if `macro_func` is a `@structure_template` wrapper; if so, it calls it directly to get AST nodes. Otherwise, it retrieves the macro's AST, prepares the execution environment, finds and processes the `AST_ACCUMULATOR_BLOCK`, executes its body, and returns the accumulated AST nodes. It handles both function-based and class-based macros.
    *   **Purpose**: To encapsulate the entire process of running a macro's Python logic to produce a list of AST nodes that will be spliced into the main program.

*   `visit_Expr(self, node: ast.Expr) -> Union[ast.Expr, List[ast.AST]]`
    *   **Role**: Overrides `ast.NodeTransformer.visit_Expr` to detect and expand macro calls.
    *   **Functionality**: When it encounters an `ast.Expr` node whose value is an `ast.Call` to a registered macro, it extracts user arguments, calls `_execute_macro_logic_ast` to get the expanded AST nodes, copies location information, updates source map, and replaces the original macro call expression with the list of generated AST statements.
    *   **Purpose**: To be the entry point for macro expansion during the AST traversal of the user's source code.

*   `visit_With(self, node: ast.With) -> Union[ast.With, ast.Assign]`
    *   **Role**: Overrides `ast.NodeTransformer.visit_With` to handle `quasi_quote_literal` context managers.
    *   **Functionality**: When it encounters an `ast.With` statement using `quasi_quote_literal`, it parses the body of the `with` statement as raw AST nodes, assigns this list of nodes to the target variable specified in `quasi_quote_literal`, and replaces the `with` statement with an `ast.Assign` node.
    *   **Purpose**: To implement the "AST Literal" technique for code blocks, allowing code to be captured as data at compile-time.

### 2.4. `py_ast_templates/quoting.py`

#### `_evaluate_ast_node(node: ast.AST, _exec_globals: Dict[str, Any]) -> Any`
*   **Role**: Internal utility for evaluating simple AST nodes into Python values.
*   **Functionality**: Recursively evaluates an AST node (e.g., `ast.Constant`, `ast.Name`, `ast.List`, `ast.Attribute`, `ast.Call`) within a given execution context (`_exec_globals`) to produce its corresponding Python value.
*   **Purpose**: Used in scenarios where an AST node needs to be resolved to a runtime Python value, such as processing pre-accumulator assignments.

#### `_handle_function_call_arg`, `_handle_list_arg`, `_handle_name_arg`, `_handle_ast_node_arg` (Internal Helper Functions)
*   **Role**: Internal helper functions for `QUASI_QUOTE_BLOCK`.
*   **Functionality**: These functions are called by `QUASI_QUOTE_BLOCK` based on the type of `arg_node` it receives. They ensure that the `arg_node` (or its elements, if it's a list) are indeed `ast.AST` objects and then append them to the provided `_accumulator` list. With the new string support, `QUASI_QUOTE_BLOCK` can also handle string arguments by parsing them into AST nodes.
*   **Purpose**: To enforce type safety and correctly append AST nodes to the accumulator within `QUASI_QUOTE_BLOCK`, including the new capability of parsing string literals into AST nodes.

### 2.5. `py_ast_templates/registry.py`

#### `TemplateMacroRegistry` (Class) - Internal Methods

*   `register_template(self, name: str, func: Callable)`
    *   **Role**: Registers a function-based macro.
    *   **Functionality**: Takes a callable function, inspects its source to parse its AST, extracts argument metadata (including `Placeholder` types and default values), and stores all this information in the `self.templates` dictionary under the given `name`.
    *   **Purpose**: To build and maintain a comprehensive registry of all function-based macro templates, making their metadata accessible for expansion.

*   `register_class_template(self, name: str, cls: Type)`
    *   **Role**: Registers a class-based macro.
    *   **Functionality**: Stores the class itself and marks it as a class template in the `self.templates` dictionary.
    *   **Purpose**: To register class-based macros, allowing the `MacroExpander` to correctly instantiate and execute them.

### 2.6. `py_ast_templates/transformer.py`

#### `TemplateASTTransformer` (Class) - Internal Methods

*   `_push_scope(self)` / `_pop_scope(self)`
    *   **Role**: Manages a stack of scopes for tracking local variables and arguments.
    *   **Functionality**: `_push_scope` adds a new scope dictionary to the stack, and `_pop_scope` removes the current scope.
    *   **Purpose**: To accurately track variable visibility and prevent unintended name resolution issues within the template's own AST.

*   `_process_template_args(self)`
    *   **Role**: Initializes placeholder values and macro context variables.
    *   **Functionality**: Iterates through the template's argument metadata. For `Placeholder` arguments, it resolves their values from `self.user_args` or defaults. For non-placeholder arguments, it stores them in `self.macro_context`.
    *   **Purpose**: To prepare the necessary substitutions and context for transforming the template's AST.

*   `_interpret_dynamic_expressions(self, node: ast.AST) -> ast.AST`
    *   **Role**: Dynamically interprets `ast.Name` nodes within the template's AST.
    *   **Functionality**: If an `ast.Name` node refers to a `Placeholder` or a variable in `self.macro_context`, it replaces that `ast.Name` node with an `ast.Constant` node containing the resolved Python value. It also handles built-ins and special names like 'ast'.
    *   **Purpose**: To substitute dynamic values into the template's AST before it is spliced into the main program, allowing macros to be parameterized.

*   `visit_FunctionDef(self, node: ast.FunctionDef) -> ast.FunctionDef` / `visit_Assign(self, node: ast.Assign) -> ast.Assign` / `visit(self, node: ast.AST) -> ast.AST`
    *   **Role**: Overrides `ast.NodeTransformer` methods for AST traversal and transformation within the template's AST.
    *   **Functionality**: These methods manage the scope stack, identify local variable definitions, and apply `_interpret_dynamic_expressions` to `ast.Name` nodes. The `visit` method also handles source map generation by recording the mapping between template lines and generated lines.
    *   **Purpose**: To perform the necessary transformations and substitutions within the macro template's own AST, preparing it for final splicing.

#### `ContextSplicer` (Class) - Internal Methods

*   `visit_Call(self, node: ast.Call) -> Any`
    *   **Role**: Overrides `ast.NodeTransformer.visit_Call` to finalize hygienic substitutions.
    *   **Functionality**: Detects calls to `__PPTMS_HYGIENIC_SUBSTITUTION__` (inserted by `_HygienicSubstituter`). It then generates a truly unique string for the original name (if not already generated), creates a new `ast.Name` node with this unique string and the correct context (Load, Store, Del), and replaces the placeholder `ast.Call` node with this new `ast.Name` node.
    *   **Purpose**: To complete the hygiene enforcement by replacing temporary placeholder calls with final, globally unique identifiers, preventing name clashes in the generated code.

### 2.7. `py_ast_templates/debug.py`

#### Core Debugging Data Models

*   `SourceLocation` (Data Class)
    *   **Role**: Represents a location in a source file for debugging purposes.
    *   **Functionality**: Stores filename, line number, and column offset information.
    *   **Purpose**: To track where in the source code a particular element originated from.

*   `SourceReference` (Data Class)
    *   **Role**: Represents a reference to a piece of original source code.
    *   **Functionality**: Stores detailed location information including start and end positions and the original text content.
    *   **Purpose**: To maintain accurate source mapping for debugging and error reporting.

*   `MacroExpansion` (Data Class)
    *   **Role**: Represents a single macro expansion event.
    *   **Functionality**: Stores information about which macro was expanded, where it was called from, its arguments, and the nodes it generated.
    *   **Purpose**: To track macro expansion for debugging and analysis.

*   `LineMapping` (Data Class)
    *   **Role**: Represents the mapping between original and expanded source code locations.
    *   **Functionality**: Maintains bidirectional mappings between original and generated line numbers.
    *   **Purpose**: To enable source code navigation between original code and expanded code.

*   `MacroDebugInfo` (Data Class)
    *   **Role**: Container for all debugging information for a single expansion.
    *   **Functionality**: Aggregates macro expansions and source mappings.
    *   **Purpose**: To provide a complete debugging context for a single macro expansion session.

#### `MacroContext` (Class) - Internal Methods

*   `get_original_source_lines(self) -> List[str]`
    *   **Role**: Provides access to the original source code lines.
    *   **Functionality**: Returns the source code split into lines.
    *   **Purpose**: To allow macros to access context about where they were called from.

*   `get_original_source_text(self, start_line: int, end_line: int = None) -> str`
    *   **Role**: Gets source text for a specific line range.
    *   **Functionality**: Returns the text of specified line(s) from the original source.
    *   **Purpose**: To provide detailed source context for macro debugging.

*   `create_source_reference(self, node: ast.AST, macro_name: str = None) -> "SourceReference"`
    *   **Role**: Creates a source reference for an AST node.
    *   **Functionality**: Generates a `SourceReference` object based on the current macro context.
    *   **Purpose**: To attach accurate source mapping information to generated AST nodes.

*   `preserve_line_numbers(self)` / `offset_line_numbers(self, start: int)` (Context Managers)
    *   **Role**: Control line number behavior in generated code.
    *   **Functionality**: Provides context managers to preserve or adjust line numbers in generated code.
    *   **Purpose**: To maintain accurate line number mapping for debugging purposes.

#### `MacroDebugAdapter` (Class) - Internal Methods

*   `_build_mappings(self)`
    *   **Role**: Pre-builds mappings for efficient lookups.
    *   **Functionality**: Creates internal lookup structures from the debug information.
    *   **Purpose**: To enable fast location and trace lookups during debugging.

*   `get_original_location(self, expanded_file: str, line: int) -> "Optional[SourceLocation]"`
    *   **Role**: Maps expanded code location back to original source.
    *   **Functionality**: Finds the original source location corresponding to a generated line.
    *   **Purpose**: To enable IDEs and debuggers to navigate from generated code to source code.

*   `get_macro_trace(self, location: "SourceLocation") -> "List[MacroExpansion]"`
    *   **Role**: Gets the chain of macros that generated code at a location.
    *   **Functionality**: Traces which macros contributed to code generation at a specific location.
    *   **Purpose**: To provide macro expansion history for debugging.

*   `get_macro_expansion_at_line(self, filename: str, line: int) -> "Optional[MacroExpansion]"`
    *   **Role**: Gets the macro expansion that generated code at a specific location.
    *   **Functionality**: Finds macro expansion associated with a specific source location.
    *   **Purpose**: To retrieve specific debug information for a given location.

*   `get_all_expansions_for_macro(self, macro_name: str) -> "List[MacroExpansion]"`
    *   **Role**: Gets all expansions for a specific macro name.
    *   **Functionality**: Retrieves all expansion records for a given macro.
    *   **Purpose**: To analyze all uses of a specific macro in the current expansion.

*   `get_expanded_code_snippet(self, expansion: "MacroExpansion", context_lines: int = 2) -> str`
    *   **Role**: Gets a code snippet of the expanded nodes.
    *   **Functionality**: Generates a string representation of the nodes generated by a macro expansion.
    *   **Purpose**: To display the actual generated code for debugging purposes.
