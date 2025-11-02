"""
Comprehensive tests for the source_map module to improve coverage to over 90%.
"""
import sys
import os


from py_ast_templates.source_map import SourceMap, SourceMapEntry


def test_source_map_entry_init():
    """Test SourceMapEntry initialization."""
    entry = SourceMapEntry(
        template_name="test_template",
        template_line=10,
        generated_line=5
    )
    
    assert entry.template_name == "test_template"
    assert entry.template_line == 10
    assert entry.generated_line == 5


def test_source_map_entry_repr():
    """Test SourceMapEntry __repr__ method."""
    entry = SourceMapEntry(
        template_name="test_template",
        template_line=10,
        generated_line=5
    )
    
    repr_str = repr(entry)
    assert "SourceMapEntry" in repr_str
    assert "test_template" in repr_str
    assert "10" in repr_str
    assert "5" in repr_str


def test_source_map_init():
    """Test SourceMap initialization."""
    source_map = SourceMap()
    assert hasattr(source_map, '_entries')
    assert isinstance(source_map._entries, list)
    assert len(source_map._entries) == 0


def test_source_map_get_entries():
    """Test SourceMap get_entries method."""
    # SourceMap doesn't have a get_entries method, so we'll test the attributes directly
    entries = [
        SourceMapEntry("template1", 1, 10),
        SourceMapEntry("template2", 2, 20)
    ]
    source_map = SourceMap(_entries=entries)
    
    # Access entries directly
    retrieved_entries = source_map._entries
    assert len(retrieved_entries) == 2
    assert retrieved_entries[0].template_name == "template1"
    assert retrieved_entries[1].template_name == "template2"


def test_source_map_add_entry():
    """Test SourceMap add_entry method."""
    source_map = SourceMap()
    
    source_map.add_entry(
        template_name="test_template",
        template_line=10,
        generated_line=5
    )
    
    assert len(source_map._entries) == 1
    entry = source_map._entries[0]
    assert entry.template_name == "test_template"
    assert entry.template_line == 10
    assert entry.generated_line == 5


def test_source_map_get_template_line():
    """Test SourceMap get_template_line method."""
    entries = [
        SourceMapEntry("template1", 1, 10),
        SourceMapEntry("template1", 2, 11),
        SourceMapEntry("template2", 1, 20)
    ]
    source_map = SourceMap(_entries=entries)
    
    # Test finding existing entry
    template_line = source_map.get_template_line(10)
    assert template_line == 1
    
    # Test finding non-existing entry
    template_line = source_map.get_template_line(15)
    assert template_line is None


def test_source_map_get_generated_line():
    """Test SourceMap get_generated_line method."""
    entries = [
        SourceMapEntry("template1", 1, 10),
        SourceMapEntry("template1", 2, 11),
        SourceMapEntry("template2", 1, 20)
    ]
    source_map = SourceMap(_entries=entries)
    
    # Test finding existing entry
    generated_line = source_map.get_generated_line(1)
    assert generated_line == 10
    
    # Test finding non-existing entry
    generated_line = source_map.get_generated_line(99)
    assert generated_line is None


def test_source_map_entry_edge_cases():
    """Test SourceMapEntry with edge case values."""
    # Test with zero values
    entry = SourceMapEntry("test", 0, 0)
    assert entry.template_line == 0
    assert entry.generated_line == 0
    
    # Test with negative values
    entry = SourceMapEntry("test", -1, -5)
    assert entry.template_line == -1
    assert entry.generated_line == -5


def test_source_map_multiple_entries():
    """Test SourceMap with multiple entries."""
    source_map = SourceMap()
    
    # Add multiple entries
    source_map.add_entry("template1", 1, 10)
    source_map.add_entry("template1", 2, 11)
    source_map.add_entry("template2", 1, 20)
    
    assert len(source_map._entries) == 3
    
    # Test finding entries
    template_line = source_map.get_template_line(11)
    assert template_line == 2
    
    generated_line = source_map.get_generated_line(2)
    assert generated_line == 11


if __name__ == "__main__":
    test_source_map_entry_init()
    test_source_map_entry_repr()
    test_source_map_init()
    test_source_map_init_with_entries()
    test_source_map_add_entry()
    test_source_map_get_template_line()
    test_source_map_get_generated_line()
    test_source_map_entry_edge_cases()
    test_source_map_multiple_entries()
    print("All comprehensive source_map tests passed!")