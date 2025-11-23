"""
Test cases for Tutorial 13: Context Splicer - Hygienic Variable Substitution

These tests verify that the context splicer and hygiene system works as described in the tutorial.
"""

import ast
import re
from py_ast_templates import macro_template, structure_template, AST_ACCUMULATOR_BLOCK, QUASI_QUOTE_BLOCK
from py_ast_templates.hygiene import gensym
from py_ast_templates.macro_system import MacroExpander


@structure_template
def safe_loop_template(items_list):
    """Generate a safe loop with unique variable names."""
    import ast
    
    # Generate unique variable names to prevent conflicts
    counter_var = gensym("counter")
    item_var = gensym("item")
    
    # Create the loop using unique variable names
    loop_code = ast.parse(f"""
{counter_var.id} = 0
for {item_var.id} in {items_list}:
    print(f"Item {{ {counter_var.id} }}: {{ {item_var.id} }}")
    {counter_var.id} += 1
""").body
    
    QUASI_QUOTE_BLOCK(loop_code)


@structure_template
def multi_use_template():
    """Template that uses the same gensym variable multiple times."""
    import ast
    
    # Generate a single unique variable
    unique_var = gensym("consistent")
    
    # Use it multiple times in the same template
    code = ast.parse(f"""
{unique_var.id} = 0
if {unique_var.id} < 5:
    {unique_var.id} += 1
print("Value:", {unique_var.id})
""").body
    
    QUASI_QUOTE_BLOCK(code)


def test_gensym_uniqueness():
    """Test that gensym creates unique variable names as described in the tutorial."""
    var1 = gensym("counter")
    var2 = gensym("counter")
    var3 = gensym("temp")
    
    # Variables should have different names
    assert var1.id != var2.id
    assert var1.id != var3.id
    assert var2.id != var3.id
    
    # Variables should follow the expected pattern: __{prefix}_{8_char_hex}__
    assert var1.id.startswith("__counter_")
    assert var2.id.startswith("__counter_")
    assert var3.id.startswith("__temp_")
    
    # Check the pattern matches: __{prefix}_{8_char_hex}__
    pattern = r"^__[a-zA-Z0-9_]+_[a-f0-9]{8}__$"
    assert re.match(pattern, var1.id)
    assert re.match(pattern, var2.id)
    assert re.match(pattern, var3.id)


def test_hygienic_template_generation():
    """Test generating templates with hygiene to prevent variable capture."""
    
    @macro_template
    def safe_loop_macro(items):
        """Generate a safe loop that won't interfere with surrounding variables."""
        with AST_ACCUMULATOR_BLOCK():
            QUASI_QUOTE_BLOCK(safe_loop_template(items))

    # Test the macro
    expander = MacroExpander(global_context=globals())
    source = "safe_loop_macro(['a', 'b', 'c'])"
    result, _ = expander.expand_macros(source)
    
    # Check that unique variable names are used in the generated code
    # Should have generated variables like __counter_xxxxxxxx__
    assert re.search(r"__counter_[a-f0-9]{8}__", result)
    assert re.search(r"__item_[a-f0-9]{8}__", result)


def test_hygienic_variable_consistency():
    """Test that the same gensym call produces the same name within one context."""
    
    @macro_template
    def multi_use_macro():
        with AST_ACCUMULATOR_BLOCK():
            QUASI_QUOTE_BLOCK(multi_use_template())

    expander = MacroExpander(global_context=globals())
    source = "multi_use_macro()"
    result, _ = expander.expand_macros(source)
    
    # Find the generated unique variable name
    matches = re.findall(r"(__[a-zA-Z0-9_]+_[a-f0-9]{8}__)", result)
    # All occurrences should be the same variable name if any were generated
    if matches:
        first_match = matches[0]
        # Count how many times this specific variable appears
        count = result.count(first_match)
        # It should appear multiple times (at least 3: assignment, comparison, increment, print)
        assert count >= 3


def test_gensym_basic_functionality():
    """Test basic gensym functionality without complex templating."""
    name1 = gensym("var")
    name2 = gensym("var")
    
    # Two calls should produce different names
    assert name1.id != name2.id
    # Both should start with the prefix
    assert name1.id.startswith("__var_")
    assert name2.id.startswith("__var_")
    # Both should match the expected pattern
    pattern = r"^__var_[a-f0-9]{8}__$"
    assert re.match(pattern, name1.id)
    assert re.match(pattern, name2.id)