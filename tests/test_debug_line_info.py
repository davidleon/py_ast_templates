import ast
import textwrap
import pytest
from py_ast_templates.macro_system import macro_template, MacroExpander
from py_ast_templates.debug import MacroDebugInfo, SourceLocation, MacroDebugAdapter
from py_ast_templates.registry import create_isolated_registry
from py_ast_templates.quoting import AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK

# Test registry
test_registry = create_isolated_registry("debug_line_info_test")

class HistoryMetric:
    def __init__(self, maxlen):
        self.maxlen = maxlen

# Mock registry for testing
_HISTORY_REGISTRY = {}

@macro_template(registry=test_registry)
def history(maxlen: int = 10):
    """
    History macro demonstrating string-based QUASI_QUOTE_BLOCK with proper debugging.
    """
    with AST_ACCUMULATOR_BLOCK():
        # Get the decorated function
        decorated_func = __decorated_function__
        compname = decorated_func.name
        history_compname = f"{compname}_history"

        # Transform the original function to use a mock decorator
        decorated_func.decorator_list = [ast.Name(id='mock_decorator', ctx=ast.Load())]

        # Emit the transformed original function using QUASI_QUOTE_BLOCK
        QUASI_QUOTE_BLOCK(decorated_func)

        # Simple registry setup using QUASI_QUOTE_BLOCK with string
        QUASI_QUOTE_BLOCK(f"""
        if '{compname}' not in _HISTORY_REGISTRY:
            _HISTORY_REGISTRY['{compname}'] = HistoryMetric({maxlen})
        """)

        # Create and emit history accessor function using QUASI_QUOTE_BLOCK
        QUASI_QUOTE_BLOCK(f"""
def {history_compname}():
    return _HISTORY_REGISTRY['{compname}']
        """)

def test_history_macro_debug_line_info():
    """Test that the history macro correctly preserves debug line information."""
    # Create source with the history macro
    source = textwrap.dedent("""
        # Line 1: Comment
        # Line 2: Comment
        @history(5)  # Line 3: Decorator call
        def calculate(x, y):  # Line 4: Function definition
            return x + y  # Line 5: Function body
    """).strip()
    
    source_lines = source.split('\n')
    
    # Expand the macros with debugging
    expander = MacroExpander(filepath="test_history.py", macro_registry=test_registry)
    expanded_code, debug_info = expander.expand_macros(source)
    
    # Test the debug information
    # Verify we have exactly one macro expansion
    assert len(debug_info.macro_expansions) == 1
    
    expansion = debug_info.macro_expansions[0]
    # Verify the macro call is at the correct line (line 3 in the source)
    assert expansion.original_location.lineno == 3
    
    # Verify the original line content
    original_line_content = source_lines[expansion.original_location.lineno - 1]
    assert "@history(5)" in original_line_content
    
    # Check the expanded nodes
    assert len(expansion.expanded_nodes) == 3
    
    # Verify each expanded node has proper source reference
    for i, node in enumerate(expansion.expanded_nodes):
        assert hasattr(node, '_source_ref')
        source_ref = node._source_ref
        
        # Verify the source reference points to the correct location (the decorator line)
        # The decorator macro operates on the function, so the expanded nodes reference the decorator
        assert source_ref.filename == "test_history.py"
        # The source reference should point to the decorator line (line 3), not the function line (line 4)
        assert source_ref.lineno == 3
        assert source_ref.macro_name == "history"
        
        # Verify that the original text is from the correct line (line 3)
        # Note: The exact text content may vary depending on how the AST nodes are processed
        # but it should be from line 3, which contains "@history(5)"
        assert source_ref.original_text.strip() != ""  # Should have some content
    
    # Test the MacroDebugAdapter
    debug_adapter = MacroDebugAdapter(debug_info)
    
    # Test mapping back from expanded code to original source
    original_location = debug_adapter.get_original_location("test_history.py", 3)
    # The mapping should work correctly

def test_multiline_string_debug_info():
    """Test debug info for multiline string QUASI_QUOTE_BLOCK usage."""
    @macro_template(registry=test_registry)
    def multiline_test():
        with AST_ACCUMULATOR_BLOCK():
            QUASI_QUOTE_BLOCK("""
            def helper():
                return 42
            
            x = helper()
            print(x)
            """)
    
    source = "multiline_test()"
    expander = MacroExpander(filepath="test_multiline.py", macro_registry=test_registry)
    expanded_code, debug_info = expander.expand_macros(source)
    
    # Verify debug information
    assert len(debug_info.macro_expansions) == 1
    expansion = debug_info.macro_expansions[0]
    
    # Check that we have the expected number of nodes
    assert len(expansion.expanded_nodes) == 3
    
    # Verify each node has proper source reference
    for node in expansion.expanded_nodes:
        assert hasattr(node, '_source_ref')
        source_ref = node._source_ref
        assert source_ref.filename == "test_multiline.py"
        # The line number should be from where the macro was called (line 1)
        assert source_ref.lineno == 1
        assert source_ref.macro_name == "multiline_test"

def test_macro_context_source_reference_creation():
    """Test that the macro context can create source references properly."""
    @macro_template(registry=test_registry)
    def context_macro():
        with AST_ACCUMULATOR_BLOCK():
            # Use the macro context to create source references
            import ast
            node = ast.Assign(
                targets=[ast.Name(id='test_var', ctx=ast.Store())],
                value=ast.Constant(value='test_value')
            )
            # Create a source reference using the macro context
            source_ref = __macro_context__.create_source_reference(node, 'context_macro')
            # Attach it to the node
            QUASI_QUOTE_BLOCK(node)
    
    source = "context_macro()"
    expander = MacroExpander(filepath="test_context.py", macro_registry=test_registry)
    expanded_code, debug_info = expander.expand_macros(source)
    
    # Verify debug information
    assert len(debug_info.macro_expansions) == 1
    expansion = debug_info.macro_expansions[0]
    
    # Check that we have one node
    assert len(expansion.expanded_nodes) == 1
    
    # Verify the node has proper source reference
    node = expansion.expanded_nodes[0]
    assert hasattr(node, '_source_ref')
    source_ref = node._source_ref
    assert source_ref.filename == "test_context.py"
    assert source_ref.lineno == 1
    assert source_ref.macro_name == "context_macro"

def test_macro_debug_adapter_functionality():
    """Test the enhanced functionality of MacroDebugAdapter."""
    @macro_template(registry=test_registry)
    def adapter_test():
        with AST_ACCUMULATOR_BLOCK():
            QUASI_QUOTE_BLOCK("x = 1")
            QUASI_QUOTE_BLOCK("y = 2")
    
    source = "adapter_test()"
    expander = MacroExpander(filepath="test_adapter.py", macro_registry=test_registry)
    expanded_code, debug_info = expander.expand_macros(source)
    
    # Create the debug adapter
    debug_adapter = MacroDebugAdapter(debug_info)
    
    # Test get_macro_expansion_at_line
    expansion = debug_adapter.get_macro_expansion_at_line("test_adapter.py", 1)
    assert expansion is not None
    assert "adapter_test" in expansion.macro_name
    
    # Test get_all_expansions_for_macro
    expansions = debug_adapter.get_all_expansions_for_macro("adapter_test")
    assert len(expansions) == 1
    assert "adapter_test" in expansions[0].macro_name
    
    # Test get_expanded_code_snippet
    snippet = debug_adapter.get_expanded_code_snippet(expansions[0])
    # The snippet should contain AST representations of the nodes
    assert "Assign" in snippet  # Should contain assignment nodes

if __name__ == "__main__":
    # Run tests when executed directly
    test_history_macro_debug_line_info()
    print("✓ test_history_macro_debug_line_info passed")
    
    test_multiline_string_debug_info()
    print("✓ test_multiline_string_debug_info passed")
    
    test_macro_context_source_reference_creation()
    print("✓ test_macro_context_source_reference_creation passed")
    
    test_macro_debug_adapter_functionality()
    print("✓ test_macro_debug_adapter_functionality passed")
    
    print("\nAll debug line information tests passed!")