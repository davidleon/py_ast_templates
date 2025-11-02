# Test Documentation: test_source_map_comprehensive.py

## Overview
This test file provides comprehensive coverage testing for the source map module in the PPTMS (Python Program Transformation Macro System). The tests aim to achieve over 90% code coverage of the source map components, validating all major functionality and edge cases.

## Test Components

### SourceMapEntry Tests
- `test_source_map_entry_init`: Tests `SourceMapEntry` initialization with template name, template line, and generated line parameters
- `test_source_map_entry_repr`: Tests `SourceMapEntry` `__repr__` method for string representation
- `test_source_map_entry_edge_cases`: Tests `SourceMapEntry` with edge case values including zero and negative line numbers

### SourceMap Tests
- `test_source_map_init`: Tests `SourceMap` initialization with empty entries list
- `test_source_map_get_entries`: Tests accessing entries in a `SourceMap` (accessing the internal `_entries` attribute)
- `test_source_map_add_entry`: Tests the `SourceMap.add_entry` method for adding source map entries
- `test_source_map_get_template_line`: Tests `SourceMap.get_template_line` method for retrieving template lines from generated lines
- `test_source_map_get_generated_line`: Tests `SourceMap.get_generated_line` method for retrieving generated lines from template lines
- `test_source_map_multiple_entries`: Tests `SourceMap` with multiple entries and lookup functionality

## Alignment with PPTMS Specification

This test file aligns with the PPTMS specification in several key ways:

1. **Source Mapping**:
   - Tests the `SourceMap` class for tracking relationships between template and generated code
   - Validates proper storage and retrieval of source map entries
   - Ensures bidirectional mapping between template lines and generated lines

2. **Source Map Entries**:
   - Tests the `SourceMapEntry` class for representing individual mapping entries
   - Validates proper initialization with template name, template line, and generated line
   - Ensures entries maintain accurate mapping information

3. **Error Handling**:
   - Tests proper handling of lookup failures for non-existent entries
   - Validates behavior with empty source maps
   - Ensures appropriate return values for found and not found cases

4. **Edge Cases**:
   - Tests handling of zero and negative line numbers
   - Validates behavior with multiple entries
   - Ensures proper string representation of entries

## Test Coverage
The test suite provides comprehensive coverage of:

1. **Core Functionality**:
   - SourceMapEntry initialization
   - SourceMapEntry string representation
   - SourceMap initialization
   - Adding entries to source maps
   - Retrieving template lines from generated lines
   - Retrieving generated lines from template lines
   - Accessing entries directly

2. **Edge Cases**:
   - Zero line numbers
   - Negative line numbers
   - Multiple entries
   - Empty source map handling
   - Non-existent entry lookups

3. **Data Integrity**:
   - Correct storage of template names
   - Accurate line number mapping
   - Proper entry retrieval
   - String representation accuracy

4. **Integration Points**:
   - Entry creation and storage
   - Bidirectional mapping functionality
   - Multiple entry management

This comprehensive test file ensures the robustness of the source mapping system by testing all major components, their interactions, and edge cases, contributing to achieving over 90% code coverage and overall reliability of the PPTMS's debugging and error reporting capabilities.