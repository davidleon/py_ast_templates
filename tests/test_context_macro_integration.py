import sys
import os
import ast

from py_ast_templates.context import MacroContext, get_global_macro_context
from py_ast_templates.macro_system import MacroExpander
from py_ast_templates.registry import create_isolated_registry, TemplateMacroRegistry, macro_template
from py_ast_templates.quoting import AST_ACCUMULATOR_BLOCK

# Define macros as regular functions for explicit registration in tests
def increment_counter_macro():
    """Macro to increment a counter (placeholder for actual AST)."""
    with AST_ACCUMULATOR_BLOCK():
        # This macro should generate AST that increments a counter
        # For now, let's generate a simple assignment to simulate an effect
        QUASI_QUOTE_BLOCK([ast.parse("counter = counter + 1").body[0]])

def get_counter_macro():
    """Macro to get the counter value (placeholder for actual AST)."""
    with AST_ACCUMULATOR_BLOCK():
        # This macro should generate AST that returns the counter value
        QUASI_QUOTE_BLOCK([ast.parse("result = counter").body[0]])

def set_shared_value_macro(value):
    """Macro to set a shared value (placeholder for actual AST)."""
    with AST_ACCUMULATOR_BLOCK():
        # This macro should generate AST that sets a shared value
        QUASI_QUOTE_BLOCK([ast.parse(f"shared_value = {repr(value)}").body[0]])

def get_shared_value_macro():
    """Macro to get the shared value (placeholder for actual AST)."""
    with AST_ACCUMULATOR_BLOCK():
        # This macro should generate AST that returns the shared value
        QUASI_QUOTE_BLOCK([ast.parse("result = shared_value").body[0]])

def set_context_value_macro(value):
    """Macro to set a context value (placeholder for actual AST)."""
    with AST_ACCUMULATOR_BLOCK():
        QUASI_QUOTE_BLOCK([ast.parse(f"context_value = {repr(value)}").body[0]])

def get_context_value_macro():
    """Macro to get a context value (placeholder for actual AST)."""
    with AST_ACCUMULATOR_BLOCK():
        QUASI_QUOTE_BLOCK([ast.parse("result = context_value").body[0]])


def test_global_context_during_actual_macro_expansion():
    """Test that macros can actually use the global context during expansion."""
    # Create an isolated registry for this test
    isolated_registry = create_isolated_registry()
    
    # Manually register macros with the isolated registry
    isolated_registry.register_template('increment_counter', increment_counter_macro)
    isolated_registry.register_template('get_counter', get_counter_macro)
    isolated_registry.register_template('set_shared_value', set_shared_value_macro)
    isolated_registry.register_template('get_shared_value', get_shared_value_macro)

    # Create a macro expander with the isolated registry
    expander = MacroExpander(macro_registry=isolated_registry)
    
    # Create source code that uses our test macros
    source_code = """
counter = 0
increment_counter()
increment_counter()
increment_counter()
get_counter()
set_shared_value("Hello World")
get_shared_value()
"""
        
    # Create a global context for the macro execution environment
    global_context = {
        'counter': 0,
        'shared_value': None,
        'ast': ast,
        'increment_counter': increment_counter_macro, # Make macro functions available in exec_globals
        'get_counter': get_counter_macro,
        'set_shared_value': set_shared_value_macro,
        'get_shared_value': get_shared_value_macro,
    }
    
    # Expand the code
    expanded_code, _ = expander.expand_macros(source_code, global_context=global_context)
    
    # Execute the expanded code to verify behavior
    exec_globals = global_context.copy()
    # Use only globals for execution to ensure all variables are placed in the global context
    exec(expanded_code, exec_globals)
    
    assert exec_globals['counter'] == 3
    assert exec_globals['shared_value'] == "Hello World"
    # After get_shared_value(), result should be "Hello World" (this overwrites the previous result from get_counter)
    assert exec_globals['result'] == "Hello World"


def test_global_context_isolation_between_expansions():
    """Test that global contexts are properly isolated between different expansions."""
    # Create an isolated registry for this test
    isolated_registry = create_isolated_registry()
    
    # Manually register macros with the isolated registry
    isolated_registry.register_template('set_context_value', set_context_value_macro)
    isolated_registry.register_template('get_context_value', get_context_value_macro)

    # Create two separate expanders with the isolated registry
    expander1 = MacroExpander(macro_registry=isolated_registry)
    expander2 = MacroExpander(macro_registry=isolated_registry)
    
    # Create global contexts for each expander's execution environment
    global_context1 = {'context_value': None, 'ast': ast}
    global_context2 = {'context_value': None, 'ast': ast}
    
    # Run first expansion
    source1 = """
set_context_value("first_expander")
get_context_value()
"""
    expanded1, _ = expander1.expand_macros(source1, global_context=global_context1)
    
    # Execute expanded1
    exec_globals1 = global_context1.copy()
    # Use only globals for execution to ensure all variables are placed in the global context
    exec(expanded1, exec_globals1)
    
    assert exec_globals1['context_value'] == "first_expander"
    assert exec_globals1['result'] == "first_expander"

    # Run second expansion
    source2 = """
set_context_value("second_expander")
get_context_value()
"""
    expanded2, _ = expander2.expand_macros(source2, global_context=global_context2)
    
    # Execute expanded2
    exec_globals2 = global_context2.copy()
    # Use only globals for execution to ensure all variables are placed in the global context
    exec(expanded2, exec_globals2)
    
    assert exec_globals2['context_value'] == "second_expander"
    assert exec_globals2['result'] == "second_expander"

    # Verify isolation: expander1's context should not be affected by expander2
    assert exec_globals1['context_value'] == "first_expander"


if __name__ == "__main__":
    test_global_context_during_actual_macro_expansion()
    test_global_context_isolation_between_expansions()
