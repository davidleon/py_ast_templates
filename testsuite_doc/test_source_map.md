# Test Documentation: test_source_map.py

## Overview
This test file provides comprehensive coverage testing for the source map module in the PPTMS (Python Program Transformation Macro System). It validates the functionality of the `SourceMap` and `SourceMapEntry` classes for tracking the relationship between template source code and generated code lines.

## Test Components

### SourceMapEntry Tests
- `test_source_map_entry_initialization`: Tests that `SourceMapEntry` initializes correctly with template name, template line, and generated line parameters

### SourceMap Tests
- `test_source_map_initialization`: Tests that `SourceMap` initializes correctly with an empty entries list
- `test_source_map_add_entry`: Tests the `SourceMap.add_entry` method for adding source map entries
- `test_source_map_get_template_line_found`: Tests `SourceMap.get_template_line` method with existing entries
- `test_source_map_get_template_line_not_found`: Tests `SourceMap.get_template_line` method with non-existing entries
- `test_source_map_get_template_line_empty`: Tests `SourceMap.get_template_line` method with an empty source map
- `test_source_map_get_generated_line_found`: Tests `SourceMap.get_generated_line` method with existing entries
- `test_source_map_get_generated_line_not_found`: Tests `SourceMap.get_generated_line` method with non-existing entries
- `test_source_map_get_generated_line_empty`: Tests `SourceMap.get_generated_line` method with an empty source map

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

## Test Coverage
The test suite provides comprehensive coverage of:

1. **Core Functionality**:
   - SourceMapEntry initialization
   - SourceMap initialization
   - Adding entries to source maps
   - Retrieving template lines from generated lines
   - Retrieving generated lines from template lines

2. **Edge Cases**:
   - Empty source map handling
   - Non-existent entry lookups
   - Multiple entry management

3. **Data Integrity**:
   - Correct storage of template names
   - Accurate line number mapping
   - Proper entry retrieval

This test file ensures the robustness of the source mapping system by testing all major components and their interactions, contributing to the overall reliability of the PPTMS's debugging and error reporting capabilities.