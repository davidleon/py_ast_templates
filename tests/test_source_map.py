import pytest
from py_ast_templates.source_map import SourceMap, SourceMapEntry

def test_source_map_entry_initialization():
    """Test that SourceMapEntry initializes correctly."""
    entry = SourceMapEntry("test_template", 10, 20)
    assert entry.template_name == "test_template"
    assert entry.template_line == 10
    assert entry.generated_line == 20

def test_source_map_initialization():
    """Test that SourceMap initializes correctly."""
    source_map = SourceMap()
    assert hasattr(source_map, '_entries')
    assert isinstance(source_map._entries, list)
    assert len(source_map._entries) == 0

def test_source_map_add_entry():
    """Test SourceMap.add_entry method."""
    source_map = SourceMap()
    
    # Add an entry
    source_map.add_entry("test_template", 10, 20)
    
    # Check that the entry was added
    assert len(source_map._entries) == 1
    entry = source_map._entries[0]
    assert isinstance(entry, SourceMapEntry)
    assert entry.template_name == "test_template"
    assert entry.template_line == 10
    assert entry.generated_line == 20

def test_source_map_get_template_line_found():
    """Test SourceMap.get_template_line with found entry."""
    source_map = SourceMap()
    
    # Add entries
    source_map.add_entry("test_template", 10, 20)
    source_map.add_entry("test_template", 15, 25)
    
    # Test finding an existing entry
    result = source_map.get_template_line(20)
    assert result == 10
    
    # Test finding another existing entry
    result = source_map.get_template_line(25)
    assert result == 15

def test_source_map_get_template_line_not_found():
    """Test SourceMap.get_template_line with not found entry."""
    source_map = SourceMap()
    
    # Add an entry
    source_map.add_entry("test_template", 10, 20)
    
    # Test not finding a non-existing entry
    result = source_map.get_template_line(30)
    assert result is None

def test_source_map_get_template_line_empty():
    """Test SourceMap.get_template_line with empty source map."""
    source_map = SourceMap()
    
    # Test not finding in an empty source map
    result = source_map.get_template_line(10)
    assert result is None

def test_source_map_get_generated_line_found():
    """Test SourceMap.get_generated_line with found entry."""
    source_map = SourceMap()
    
    # Add entries
    source_map.add_entry("test_template", 10, 20)
    source_map.add_entry("test_template", 15, 25)
    
    # Test finding an existing entry
    result = source_map.get_generated_line(10)
    assert result == 20
    
    # Test finding another existing entry
    result = source_map.get_generated_line(15)
    assert result == 25

def test_source_map_get_generated_line_not_found():
    """Test SourceMap.get_generated_line with not found entry."""
    source_map = SourceMap()
    
    # Add an entry
    source_map.add_entry("test_template", 10, 20)
    
    # Test not finding a non-existing entry
    result = source_map.get_generated_line(30)
    assert result is None

def test_source_map_get_generated_line_empty():
    """Test SourceMap.get_generated_line with empty source map."""
    source_map = SourceMap()
    
    # Test not finding in an empty source map
    result = source_map.get_generated_line(10)
    assert result is None