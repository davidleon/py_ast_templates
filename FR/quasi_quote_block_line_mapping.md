# Feature Request: Improved Line Number Mapping for String-Based QUASI_QUOTE_BLOCK

## Status
**Proposed** - Not yet implemented

## Summary
Enable accurate source line mapping for string-based `QUASI_QUOTE_BLOCK` calls, similar to how `quasi_quote_literal` currently provides precise line number tracking.

## Current Behavior

### What Works (quasi_quote_literal)
```python
@macro_template
def working_macro(divisor: int):
    with quasi_quote_literal() as generated_code:
        def _generated_function():
            result = 10 / divisor  # expected exception
            print(f'Result: {result}')
    
    with AST_ACCUMULATOR_BLOCK():
        QUASI_QUOTE_BLOCK(generated_code)
```

✅ **Result**: Errors in generated code correctly map to line 5 (the `# expected exception` line)

### What Doesn't Work (String-based QUASI_QUOTE_BLOCK)
```python
@macro_template
def problematic_macro(divisor: int):
    with AST_ACCUMULATOR_BLOCK():
        QUASI_QUOTE_BLOCK(f"result = 10 / {divisor}")  # Line 4
        QUASI_QUOTE_BLOCK("print(f'Result: {result}')")  # Line 5
```

❌ **Result**: Errors in generated code map to the macro CALL site (where `problematic_macro(0)` is invoked), not to line 4 where the problematic code was generated.

## Desired Behavior

When using string-based `QUASI_QUOTE_BLOCK`, the source map should record:
- **Generated line N** → **Template file, line X** (where QUASI_QUOTE_BLOCK was called)

For the example above, if the division by zero happens on generated line 1, the error should map back to line 4 of the template file.

## Technical Challenges

### Challenge 1: Runtime vs. Compile-Time Line Numbers
- `QUASI_QUOTE_BLOCK` is called during **macro execution** (runtime within `exec()` context)
- Python's `inspect.currentframe().f_back.f_lineno` returns line numbers **relative to compiled bytecode**, not the original source file
- The exec'd code's line numbers don't correspond to the original `.py` file

### Challenge 2: Multiple Execution Contexts
- Macros are:
  1. Parsed from source (AST with correct line numbers)
  2. Transformed (AST transformed but line numbers may shift)
  3. Compiled to bytecode (line numbers reset relative to code object)
  4. Executed via `exec()` (frame line numbers relative to bytecode)

### Challenge 3: Dynamic Code Generation
- String-based QUASI_QUOTE_BLOCK generates AST from strings at runtime
- The generated AST nodes have no inherent connection to the source line where QUASI_QUOTE_BLOCK was called

### Challenge 4: Serialization and Line Number Reset (quasi_quote_literal) - RESOLVED
- `quasi_quote_literal` uses `pickle` to serialize AST nodes.
- **Fixed**: We now adjust the line numbers of the macro function's AST before execution, adding the offset from the original file. This ensures that when nodes are pickled, they carry the correct absolute line numbers.


## Proposed Solutions

### Option 1: AST-Based Line Number Injection (Recommended)
Before executing the macro:
1. Parse the macro function's source to identify all `QUASI_QUOTE_BLOCK` calls and their line numbers
2. Transform the macro AST to inject line metadata into each QUASI_QUOTE_BLOCK call
3. During execution, QUASI_QUOTE_BLOCK can access this metadata

**Implementation Sketch**:
```python
# In MacroExpander, before executing macro:
class QQBLineFinder(ast.NodeVisitor):
    def visit_Call(self, node):
        if is_quasi_quote_block_call(node):
            # Inject line number as an extra argument
            node.args.append(ast.Constant(value=node.lineno))

# In QUASI_QUOTE_BLOCK:
def QUASI_QUOTE_BLOCK(arg_node, _accumulator, exec_globals=None, _source_line=None):
    # Use _source_line if provided
    if _source_line:
        for node in newly_added_nodes:
            node._template_source_line = _source_line
```

### Option 2: Execution Trace Mapping
Maintain a counter during macro execution:
1. Counter increments with each QUASI_QUOTE_BLOCK call
2. Pre-scan the macro AST to build a map: `{call_index -> line_number}`
3. Use the counter to look up the correct line number

**Challenges**: Requires careful handling of control flow (loops, conditionals)

### Option 3: Compile with Original Filename
Compile the macro function with the actual source filename and adjust line offsets:
```python
compiled_block = compile(accumulator_block_ast, actual_filename, 'exec',
                        dont_inherit=True)
```

Then use `inspect` to get real line numbers.

**Challenges**: AST line numbers may not align perfectly after transformation

## Test Cases

```python
def test_string_quasi_quote_block_line_mapping():
    @macro_template
    def test_macro(divisor: int):
        with AST_ACCUMULATOR_BLOCK():
            QUASI_QUOTE_BLOCK(f"result = 10 / {divisor}")  # Line X
    
    expander = MacroExpander(filepath="test.py")
    code, debug_info = expander.expand_macros("test_macro(0)")
   
    # Execute and capture error
    try:
        exec(compile(ast.parse(code), "test.py", "exec"))
    except ZeroDivisionError as e:
        # Should map to line X, not the macro call site
        assert_error_maps_to_line(e, expander, line=X)
```

## Benefits

1. **Better Developer Experience**: Pinpoint exactly which QUASI_QUOTE_BLOCK generated problematic code
2. **Consistency**: Both `quasi_quote_literal` and string-based QUASI_QUOTE_BLOCK provide accurate line mapping
3. **Easier Debugging**: Macro authors can quickly identify and fix issues

## Alternatives Considered

### Alternative: Deprecate String-Based QUASI_QUOTE_BLOCK
- **Pro**: Simplifies codebase, encourages best practices
- **Con**: Removes a convenient feature for simple code generation

### Alternative: Document Current Limitation
- **Pro**: No implementation effort
- **Con**: Poor developer experience remains

## Related Work

- `test_debug_utils_output.py`: Demonstrates working line mapping with `quasi_quote_literal`
- `print_template_error_hint()`: Already supports source map-based error reporting
- `MacroExpander.macro_call_locations`: Infrastructure for source mapping exists

## References

- **Source Preservation**: `source_preserving_decorator` in `core.py`
- **Line Mapping Tests**: `tests/test_debug_utils_output.py`
- **Frame Introspection**: Python's `inspect` module documentation

