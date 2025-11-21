# py\_ast\_templates Core API Documentation

This document outlines the core classes, decorators, and functions within the `py_ast_templates` library, detailing their API and functionality. This information is intended to facilitate understanding and replication of the macro system's implementation.

## 1. Core Components and API

### 1.1 `@macro_template` (Decorator)
*   **Source**: `py_ast_templates/registry.py`
*   **Functionality**: Marks a Python function as a top-level macro entry point. The `MacroExpander` executes the body of this function at compile-time to perform macro logic. **Crucially, to generate AST, all `QUASI_QUOTE_BLOCK` calls must be placed within an `AST_ACCUMULATOR_BLOCK` inside the function body.** This block provides the necessary context for AST accumulation.
    This decorator can also be used as a function decorator to transform decorated functions.
*   **API**:
    ```python
    def macro_template(func: Callable) -> Callable:
        # ... implementation ...
    ```
    *   `func`: The Python function to be registered as a macro.
*   **Usage**:
    ```python
    # As a macro call
    @macro_template
    def my_macro(value: Placeholder[int]):
        with AST_ACCUMULATOR_BLOCK() as acc:
            # ... AST generation logic ...
            QUASI_QUOTE_BLOCK(ast.parse(f"result = {value} * 2").body[0])
    
    # As a function decorator
    @macro_template
    def add_logging(prefix: Placeholder[str]):
        # Get the decorated function from the special argument
        decorated_func = __decorated_function__
        with AST_ACCUMULATOR_BLOCK() as acc:
            # ... AST generation logic using decorated_func ...
            QUASI_QUOTE_BLOCK(decorated_func)
    
    # Usage as decorator
    @add_logging("DEBUG")
    def calculate(x, y):
        return x + y
    ```

### 1.2. `@macro_template_class` (Decorator)
*   **Source**: `py_ast_templates/registry.py`
*   **Functionality**: Marks a Python class as a stateful macro template. This allows for more complex macro logic where state can be managed across multiple method calls within the macro's execution scope. The `__call__` method of the class instance is typically used as the primary AST generation entry point.
*   **API**:
    ```python
    def macro_template_class(cls: Type) -> Type:
        # ... implementation ...
    ```
    *   `cls`: The Python class to be registered as a class macro.
*   **Usage**:
    ```python
    @macro_template_class
    class QueryBuilder:
        def __init__(self, table_name):
            self.table = table_name
            self.filters = []

        def add_filter(self, filter_string):
            self.filters.append(filter_string)
            
        def __call__(self): # Or another method called by the macro
            # ... AST generation based on self.filters ...
            pass
    ```

### 1.3. `@structure_template` (Decorator)
*   **Source**: `py_ast_templates/core.py` (intended implementation)
*   **Functionality**: This is a core innovation. It transforms a Python function into a composable, self-contained AST-generating unit. At decoration time, it rewrites the function's AST to:
    1.  Inject a local accumulator (e.g., `__accumulator = []`).
    2.  Transform all `QUASI_QUOTE_BLOCK(arg)` calls within its lexical scope to append `arg` (as an AST node) to this accumulator. This prevents premature evaluation of `arg` (the "AST Literal" technique).
    3.  Inject a `return __accumulator` statement at the end.
    The decorated function, when called, executes its Python logic and returns a list of AST nodes it has accumulated.
*   **API**:
    ```python
    def structure_template(func: Callable) -> Callable:
        # ... implementation ...
    ```
    *   `func`: The Python function to be transformed into an AST-generating component.
*   **Usage**:
    ```python
    @structure_template
    def create_guarded_block(var_name: UniqueName):
        exception_var = gensym("e")
        QUASI_QUOTE_BLOCK(
            ast.parse(f"""
try:
    pass
except Exception as {exception_var.id}:
    print(f"An error occurred: {{{exception_var.id}}}")
""").body[0]
        )
        # Implicit return of accumulated AST nodes
    ```

### 1.4. `Placeholder[T]` (Type Hint)
*   **Source**: `py_ast_templates/core.py`
*   **Functionality**: A generic type hint used in `@macro_template` function signatures. It indicates that an argument will be substituted with a value (which can be an AST node or a Python literal) during the macro expansion process. `T` specifies the expected type of the substituted value.
*   **API**:
    ```python
    class Placeholder(Generic[T]):
        pass
    ```
*   **Usage**:
    ```python
    @macro_template
    def my_macro(value: Placeholder[int]): # 'value' will be substituted
        pass
    ```

### 1.5. `UniqueName` (Class)
*   **Source**: `py_ast_templates/hygiene.py`
*   **Functionality**: A wrapper class that holds a globally unique identifier string. Used to ensure hygienic macro expansion by preventing name collisions between generated code and user code.
*   **API**:
    ```python
    class UniqueName:
        def __init__(self, prefix: str):
            self.id = f"__{prefix}_{uuid.uuid4().hex[:8]}__"
    ```
    *   `prefix`: A string prefix for the unique identifier.
    *   `id`: The generated unique identifier string.
*   **Usage**:
    ```python
    my_var = gensym("my_variable")
    # my_var.id will be a unique string like "__my_variable_abcdef12__"
    ```

### 1.6. `gensym` (Function)
*   **Source**: `py_ast_templates/hygiene.py`
*   **Functionality**: A factory function that generates and returns a `UniqueName` object.
*   **API**:
    ```python
    def gensym(prefix: str = "temp") -> UniqueName:
        # ... implementation ...
    ```
    *   `prefix`: (Optional) A string prefix for the unique identifier. Defaults to "temp".
*   **Usage**: See `UniqueName` example.

### 1.7. `AST_ACCUMULATOR_BLOCK` (Context Manager)
*   **Source**: `py_ast_templates/quoting.py`
*   **Functionality**: Defines the scope within a `@macro_template` function where procedural AST generation occurs. Code inside this block is executed as normal Python logic, but only `QUASI_QUOTE_BLOCK` calls within it contribute to the accumulated AST.
*   **API**:
    ```python
    class AST_ACCUMULATOR_BLOCK:
        def __init__(self, accumulator=None):
            self.accumulator = accumulator or []
        def __enter__(self):
            return self.accumulator
        def __exit__(self, exc_type, exc_val, exc_tb):
            pass
    ```
    *   `accumulator`: (Optional) An external list to use as the accumulator. If not provided, an internal one is used.
*   **Usage**:
    ```python
    with AST_ACCUMULATOR_BLOCK() as my_ast_list:
        # ... Python logic ...
        QUASI_QUOTE_BLOCK(some_ast_node)
    ```

### 1.8. `QUASI_QUOTE_BLOCK` (Function)
*   **Source**: `py_ast_templates/quoting.py`
*   **Functionality**: The explicit command to emit AST nodes. **This function can only be used in two contexts:** 1) inside a function decorated with `@structure_template`, or 2) inside an `AST_ACCUMULATOR_BLOCK` within a `@macro_template` function. Calling it anywhere else will result in a `TypeError`. It appends its argument (an `ast.AST` node, a list of nodes, or a code string) to the active accumulator.
*   **API**:
    ```python
    def QUASI_QUOTE_BLOCK(arg_node: Any, _accumulator: List[ast.AST]):
        # ... implementation ...
    ```
    *   `arg_node`: The AST node (or list of AST nodes) to be emitted, or a string containing valid Python code.
    *   `_accumulator`: The list where the AST nodes are accumulated (injected by the `MacroExpander` or `@structure_template`).
*   **Usage**:
    ```python
    # Traditional AST node usage
    QUASI_QUOTE_BLOCK(ast.parse("print('Hello')").body[0])
    QUASI_QUOTE_BLOCK([ast.parse("x = 1").body[0], ast.parse("y = 2").body[0]])
    
    # New string-based usage (enhanced functionality)
    QUASI_QUOTE_BLOCK("print('Hello from string macro')")
    QUASI_QUOTE_BLOCK("x = 42\ny = x * 2")
    QUASI_QUOTE_BLOCK(f"print('Value is: {some_variable}')")
    
    # Multi-line string usage
    QUASI_QUOTE_BLOCK("""
    def helper_function():
        return "This is a helper"
    
    result = helper_function()
    print(result)
    """)
    ```
*   **Correct vs. Incorrect Usage in `@macro_template`**:

    The following example demonstrates the correct and incorrect ways to use `QUASI_QUOTE_BLOCK` inside a `@macro_template`.

    ```python
    from py_ast_templates import macro_template, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK, Placeholder

    # INCORRECT: This will raise a TypeError
    @macro_template
    def incorrect_macro(var_name: Placeholder[str]):
        # This call is in an invalid context. The MacroExpander does not inject
        # the accumulator here, leading to a TypeError for the missing `_accumulator` argument.
        QUASI_QUOTE_BLOCK(f"{var_name} = 'hello'")

    # CORRECT: The call is wrapped in the required block
    @macro_template
    def correct_macro(var_name: Placeholder[str]):
        # By wrapping the call in AST_ACCUMULATOR_BLOCK, we provide the
        # necessary context for the MacroExpander to inject the accumulator.
        with AST_ACCUMULATOR_BLOCK():
            QUASI_QUOTE_BLOCK(f"{var_name} = 'hello'")
    ```

### 1.9. `quasi_quote_literal` (Context Manager)
*   **Source**: `py_ast_templates/quoting.py` and `py_ast_templates/macro_system.py`
*   **Functionality**: This context manager is primarily for compile-time AST transformation. It forces the `MacroExpander` to treat the enclosed code block as raw source code for AST parsing, rather than executing it. The parsed AST nodes are then assigned to the target variable specified in its constructor. This is crucial for reliably capturing the AST of nested functions or complex expressions.
*   **API**:
    ```python
    class quasi_quote_literal:
        def __init__(self, target_var_name: str):
            self.target_var_name = target_var_name
        def __enter__(self):
            pass
        def __exit__(self, exc_type, exc_val, exc_tb):
            pass
    ```
    *   `target_var_name`: The name of the variable (as a string literal) to which the captured AST nodes will be assigned.
*   **Usage**:
    ```python
    with quasi_quote_literal("nested_func_ast"):
        def _helper():
            return 1 + 1
    # After macro expansion, nested_func_ast will contain the AST for _helper
    ```

### 1.10. `CAPTURE_CODE` (Context Manager)
*   **Source**: `py_ast_templates/capture_code.py` and `py_ast_templates/macro_system.py`
*   **Functionality**: This context manager allows you to capture a block of Python code as a list of AST nodes without executing it. **It must be used with an `as` clause** to assign the captured nodes to a variable. The captured nodes can then be manipulated or added to a macro's output inside an `AST_ACCUMULATOR_BLOCK`.
*   **API**:
    ```python
    class CAPTURE_CODE:
        def __init__(self):
            pass
        def __enter__(self):
            pass
        def __exit__(self, exc_type, exc_val, exc_tb):
            pass
    ```
*   **Usage**:
    ```python
    # Capture a block of code into the 'my_nodes' variable
    with CAPTURE_CODE() as my_nodes:
        x = 10
        y = x + 5
        print(y)
    
    # `my_nodes` is now a list of AST nodes that can be manipulated.
    # To add them to the macro's output, use QUASI_QUOTE_BLOCK.
    with AST_ACCUMULATOR_BLOCK():
        QUASI_QUOTE_BLOCK(my_nodes)
    ```

### 1.11. `MacroExpander` (Class)
*   **Source**: `py_ast_templates/macro_system.py`
*   **Functionality**: The central AST transformer that orchestrates the entire macro expansion process. It traverses the user's source code, identifies macro calls (`@macro_template` and `@macro_template_class`), executes their Python logic (which in turn calls `@structure_template` functions), collects the generated AST nodes, and splices them into the main AST. It also handles hygiene and source mapping.
*   **API**:
    ```python
    class MacroExpander(ast.NodeTransformer):
        def __init__(self, global_context: Dict[str, Any] = None, local_context: Dict[str, Any] = None, filepath: str = "<string>"):
            # ... initialization ...
        
        def expand_macros(self, source_code: str) -> Tuple[str, List[Tuple[int, str, int, str]]]:
            # ... implementation ...
        
        # Internal methods:
        # _prepare_execution_environment(...)
        # _find_accumulator_block_body(...)
        # _process_pre_accumulator_assignments(...)
        # _execute_accumulator_block(...)
        # _execute_macro_logic_ast(...)
        # visit_Expr(...)
        # visit_With(...)
    ```
    *   `global_context`: (Optional) A dictionary of global variables to make available during macro execution.
    *   `local_context`: (Optional) A dictionary of local variables to make available during macro execution.
    *   `filepath`: (Optional) The path to the source file being transformed, used for source mapping.
    *   `expand_macros(source_code)`: The main method to trigger macro expansion. Returns the transformed source code and a list of source map entries.

### 1.12. `TemplateASTTransformer` (Class)
*   **Source**: `py_ast_templates/transformer.py`
*   **Functionality**: This class is responsible for applying transformations *within* a specific macro template's AST. It handles the substitution of `Placeholder` arguments with user-provided values and resolves other dynamic expressions within the template's own AST. It also contributes to source mapping.
*   **API**:
    ```python
    class TemplateASTTransformer(ast.NodeTransformer):
        def __init__(self, template_name: str, user_args: Dict[str, Any]):
            # ... initialization ...
        
        def transform(self) -> ast.AST:
            # ... implementation ...
        
        # Internal methods:
        # _process_template_args(...)
        # _interpret_dynamic_expressions(...)
        # visit_FunctionDef(...)
        # visit_Assign(...)
        # visit(...)
    ```
    *   `template_name`: The registered name of the macro template to transform.
    *   `user_args`: A dictionary of arguments provided by the user when calling the macro.
    *   `transform()`: Returns the transformed AST of the macro template's generated function.

### 1.13. `ContextSplicer` (Class)
*   **Source**: `py_ast_templates/transformer.py`
*   **Functionality**: An AST transformer that performs hygiene enforcement as a post-processing step. It iteratively replaces special placeholder calls (`__PPTMS_HYGIENIC_SUBSTITUTION__`) inserted by `_HygienicSubstituter` (from `hygiene.py`) with actual unique identifier strings, ensuring that generated names do not clash with existing code.
*   **API**:
    ```python
    class ContextSplicer(ast.NodeTransformer):
        def __init__(self):
            self.changes_made = False
            self.unique_name_map: Dict[str, str] = {}
        
        def visit_Call(self, node: ast.Call) -> Any:
            # ... implementation ...
    ```
    *   `changes_made`: A boolean flag indicating if any changes were made during a traversal, used for iterative application.
    *   `unique_name_map`: Stores the mapping from original hygienic names to generated unique strings.

### 1.14. `TemplateMacroRegistry` (Class)
*   **Source**: `py_ast_templates/registry.py`
*   **Functionality**: A singleton registry that stores metadata (original function, parsed AST, argument metadata, source code, etc.) for all registered `@macro_template` functions and `@macro_template_class` classes.
*   **API**:
    ```python
    class TemplateMacroRegistry:
        def __init__(self):
            self.templates: Dict[str, Dict[str, Any]] = {}
        
        def register_template(self, name: str, func: Callable):
            # ... implementation ...
        
        def get_template(self, name: str) -> Dict[str, Any]:
            # ... implementation ...
        
        def register_class_template(self, name: str, cls: Type):
            # ... implementation ...
    ```
    *   `templates`: A dictionary storing all registered macro templates.
    *   `register_template(name, func)`: Registers a function-based macro.
    *   `get_template(name)`: Retrieves metadata for a registered macro.
    *   `register_class_template(name, cls)`: Registers a class-based macro.

### 1.15. `SourceLocation` (Data Class)
*   **Source**: `py_ast_templates/debug.py`
*   **Functionality**: Represents a location in a source file, used for debugging and source mapping.
*   **API**:
    ```python
    @dataclass
    class SourceLocation:
        filename: str
        lineno: int
        col_offset: int
    ```
    *   `filename`: The source file name.
    *   `lineno`: The line number (1-indexed).
    *   `col_offset`: The column offset.

### 1.16. `SourceReference` (Data Class)
*   **Source**: `py_ast_templates/debug.py`
*   **Functionality**: Represents a reference to a piece of original source code, used for debugging and source mapping.
*   **API**:
    ```python
    @dataclass
    class SourceReference:
        filename: str
        lineno: int
        col_offset: int
        end_lineno: int
        end_col_offset: int
        original_text: str
        macro_name: Optional[str] = None
    ```
    *   `filename`: The source file name.
    *   `lineno`: The starting line number (1-indexed).
    *   `col_offset`: The starting column offset.
    *   `end_lineno`: The ending line number (1-indexed).
    *   `end_col_offset`: The ending column offset.
    *   `original_text`: The original source text.
    *   `macro_name`: The name of the macro that generated this code (optional).

### 1.17. `MacroContext` (Class)
*   **Source**: `py_ast_templates/debug.py`
*   **Functionality**: The context object available to macros as `__macro_context__`, providing access to source information and control over the expansion process.
*   **API**:
    ```python
    class MacroContext:
        def __init__(self, original_location: "SourceLocation", macro_args: Dict[str, Any], source_code: str):
            # ... implementation ...
        
        def get_original_source_lines(self) -> List[str]:
            # ... implementation ...
        
        def get_original_source_text(self, start_line: int, end_line: int = None) -> str:
            # ... implementation ...
        
        def create_source_reference(self, node: ast.AST, macro_name: str = None) -> "SourceReference":
            # ... implementation ...
        
        @contextmanager
        def preserve_line_numbers(self):
            # ... implementation ...
        
        @contextmanager
        def offset_line_numbers(self, start: int):
            # ... implementation ...
    ```
    *   `original_location`: Location where the macro was called.
    *   `get_original_source_lines()`: Returns original source code as lines.
    *   `get_original_source_text(start_line, end_line)`: Returns source text for a line range.
    *   `create_source_reference(node, macro_name)`: Creates a source reference for an AST node.
    *   `preserve_line_numbers()`: Context manager to preserve line numbers.
    *   `offset_line_numbers(start)`: Context manager to offset line numbers.

### 1.18. `MacroDebugAdapter` (Class)
*   **Source**: `py_ast_templates/debug.py`
*   **Functionality**: Provides a high-level API for debuggers to access macro expansion information.
*   **API**:
    ```python
    class MacroDebugAdapter:
        def __init__(self, debug_info: "MacroDebugInfo"):
            # ... implementation ...
        
        def get_original_location(self, expanded_file: str, line: int) -> "Optional[SourceLocation]":
            # ... implementation ...
        
        def get_macro_trace(self, location: "SourceLocation") -> "List[MacroExpansion]":
            # ... implementation ...
        
        def get_macro_expansion_at_line(self, filename: str, line: int) -> "Optional[MacroExpansion]":
            # ... implementation ...
        
        def get_all_expansions_for_macro(self, macro_name: str) -> "List[MacroExpansion]":
            # ... implementation ...
        
        def get_expanded_code_snippet(self, expansion: "MacroExpansion", context_lines: int = 2) -> str:
            # ... implementation ...
    ```
    *   `get_original_location(expanded_file, line)`: Maps expanded code location back to original source.
    *   `get_macro_trace(location)`: Gets the chain of macros that generated code at a location.
    *   `get_macro_expansion_at_line(filename, line)`: Gets macro expansion at a specific line.
    *   `get_all_expansions_for_macro(macro_name)`: Gets all expansions for a macro name.
    *   `get_expanded_code_snippet(expansion, context_lines)`: Gets code snippet of expanded nodes.

### 1.19. Source-Aware AST Utilities
*   **Source**: `py_ast_templates/source_aware_ast.py`
*   **Functionality**: Factory functions for creating AST nodes with attached source references for improved debugging.
*   **API**:
    ```python
    def create_node(node_type, *args, source_ref: Optional[SourceReference] = None, **kwargs):
        # ... implementation ...
    
    def FunctionDef(..., source_ref: Optional[SourceReference] = None, **kwargs):
        # ... implementation ...
    
    def Assign(..., source_ref: Optional[SourceReference] = None, **kwargs):
        # ... implementation ...
    
    # And many more factory functions for common AST node types...
    
    def attach_source_reference(node: ast.AST, source_ref: SourceReference) -> ast.AST:
        # ... implementation ...
    
    def get_source_reference(node: ast.AST) -> Optional[SourceReference]:
        # ... implementation ...
    
    def has_source_reference(node: ast.AST) -> bool:
        # ... implementation ...
    ```
    *   These factory functions create AST nodes with attached `SourceReference` objects for debugging.
    *   `attach_source_reference`: Attaches a source reference to an existing node.
    *   `get_source_reference`: Gets the attached source reference from a node.
    *   `has_source_reference`: Checks if a node has a source reference attached.

## 2. Key Concepts

*   **Hygiene**: The mechanism (primarily `UniqueName`, `gensym`, and `ContextSplicer`) that ensures generated code does not accidentally capture or clash with existing names in the user's code.
*   **AST Literal Technique**: The approach used by `@structure_template` and `quasi_quote_literal` to treat code blocks or expressions as raw AST data rather than executing them prematurely. This allows for direct manipulation and splicing of AST nodes.
*   **Two-Phase Expansion**:
    1.  **Phase 1 (Macro Logic Execution)**: The `MacroExpander` executes the Python logic of `@macro_template` functions. During this phase, `@structure_template` functions are called, and `QUASI_QUOTE_BLOCK` calls accumulate AST nodes. `quasi_quote_literal` and `CAPTURE_CODE` blocks are transformed into AST assignments.
    2.  **Phase 2 (Hygiene Enforcement and Splicing)**: After the initial AST generation, `ContextSplicer` iteratively applies hygienic substitutions and finalizes the generated AST before unparsing.

## 3. Usage Workflow

1.  **Define Macro Templates**: Use `@macro_template` for simple function-based macros or `@macro_template_class` for stateful macros.
2.  **Define Structure Templates**: Use `@structure_template` for reusable, composable AST-generating helper functions. These functions will use `QUASI_QUOTE_BLOCK` to emit AST.
3.  **Use `quasi_quote_literal` or `CAPTURE_CODE`**: Employ `quasi_quote_literal` to capture code blocks as AST data directly when needed, especially for nested functions. Use `CAPTURE_CODE` for a simpler syntax to capture code blocks as AST.
4.  **Apply Macro Expansion**: Instantiate `MacroExpander` with the desired global/local contexts and call its `expand_macros` method with the source code containing macro calls.
5.  **Compile and Execute**: Use `py_ast_templates.compiler.compile_ast` and `py_ast_templates.compiler.exec_ast` to compile and execute the transformed AST.
