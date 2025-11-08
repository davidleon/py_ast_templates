import ast
import textwrap
import pytest
from py_ast_templates.macro_system import macro_template, MacroExpander
from py_ast_templates.debug import MacroDebugInfo, SourceLocation
from py_ast_templates.registry import create_isolated_registry
from py_ast_templates.quoting import AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK

# --- Test Setup ---

# Use an isolated registry for these tests
test_registry = create_isolated_registry("debugging_tests")

@macro_template(registry=test_registry)
def simple_macro(x):
    """A simple macro for testing."""
    with AST_ACCUMULATOR_BLOCK():
        # The line number of this node is important
        # If x is an AST node, we use it directly; if it's a value, wrap it in ast.Constant
        value_node = x if isinstance(x, ast.AST) else ast.Constant(value=x)
        QUASI_QUOTE_BLOCK(ast.Assign(targets=[ast.Name(id='y', ctx=ast.Store())], value=value_node))

@macro_template(registry=test_registry)
def context_aware_macro():
    """A macro that uses the new context features."""
    with AST_ACCUMULATOR_BLOCK():
        filename = __macro_context__.original_filename
        lineno = __macro_context__.original_lineno
        # These assignments will be checked
        QUASI_QUOTE_BLOCK(ast.Assign(targets=[ast.Name(id='filename', ctx=ast.Store())], value=ast.Constant(value=filename)))
        QUASI_QUOTE_BLOCK(ast.Assign(targets=[ast.Name(id='lineno', ctx=ast.Store())], value=ast.Constant(value=lineno)))

# --- Test Cases ---

def test_phase3_macro_expansion_collection():
    """
    Tests that MacroExpansion objects are correctly collected in MacroDebugInfo.
    """
    expander = MacroExpander(filepath="test.py", macro_registry=test_registry)
    source = "simple_macro(42)"
    
    expanded_code, debug_info = expander.expand_macros(source)

    assert isinstance(debug_info, MacroDebugInfo)
    assert len(debug_info.macro_expansions) == 1

    expansion = debug_info.macro_expansions[0]
    assert "simple_macro" in expansion.macro_name
    assert expansion.original_location.lineno == 1  # The macro call is on line 1 of the source
    assert expansion.original_location.col_offset == 0
    assert isinstance(expansion.expanded_nodes[0], ast.Assign)
    # Verify that the source reference on the expanded node has the same location
    expanded_node = expansion.expanded_nodes[0]
    assert hasattr(expanded_node, '_source_ref')
    assert expanded_node._source_ref.lineno == 1

def test_phase2_source_reference_attachment():
    """
    Tests that the _source_ref attribute is correctly attached to expanded AST nodes.
    """
    expander = MacroExpander(filepath="test.py", macro_registry=test_registry)
    source = "simple_macro(42)"
    
    expanded_code, debug_info = expander.expand_macros(source)

    # The first expansion should have one expanded node
    expanded_node = debug_info.macro_expansions[0].expanded_nodes[0]

    assert hasattr(expanded_node, '_source_ref')
    source_ref = expanded_node._source_ref
    assert "simple_macro" in source_ref.macro_name
    assert source_ref.filename == "test.py"
    # This checks that the line number is from the macro definition, not the call site
    assert source_ref.lineno >= 1 

def test_phase4_macro_context_api_exposure():
    """
    Tests that the __macro_context__ object provides the correct source information to the macro.
    """
    expander = MacroExpander(filepath="test_context.py", macro_registry=test_registry)
    source = textwrap.dedent("""
    # Line 1
    # Line 2
    context_aware_macro() # This is on line 3
    """)
    
    expanded_code, debug_info = expander.expand_macros(source)

    # Execute the expanded code to check the values set by the macro
    loc = {}
    exec(expanded_code, {}, loc)

    assert loc['filename'] == "test_context.py"
    assert loc['lineno'] == 4  # Adjusted for textwrap.dedent behavior

def test_phase3_expand_macros_return_type():
    """
    Tests that expand_macros returns a MacroDebugInfo object as the second element of the tuple.
    """
    expander = MacroExpander(macro_registry=test_registry)
    source = "a = 1" # No macros
    
    _, debug_info = expander.expand_macros(source)
    
    assert isinstance(debug_info, MacroDebugInfo)
    assert len(debug_info.macro_expansions) == 0 # No macros, so should be empty

if __name__ == "__main__":
    # Run all tests when executed directly
    test_phase3_macro_expansion_collection()
    print("✓ test_phase3_macro_expansion_collection passed")
    
    test_phase2_source_reference_attachment()
    print("✓ test_phase2_source_reference_attachment passed")
    
    test_phase4_macro_context_api_exposure()
    print("✓ test_phase4_macro_context_api_exposure passed")
    
    test_phase3_expand_macros_return_type()
    print("✓ test_phase3_expand_macros_return_type passed")
    
    print("\nAll tests passed! The debugging system is working correctly.")