# Test Documentation: test_transformer_context_splicer.py

## Overview
This test file provides focused coverage testing for the `ContextSplicer` class in the PPTMS (Python Program Transformation Macro System). It validates the functionality of the context splicer for handling hygienic substitution calls and maintaining unique name mappings.

## Test Components

### ContextSplicer Tests
- `test_context_splicer_initialization`: Tests that `ContextSplicer` initializes correctly with default values
- `test_context_splicer_visit_call_with_hygienic_substitution`: Tests handling of `__PPTMS_HYGIENIC_SUBSTITUTION__` calls with Load context
- `test_context_splicer_visit_call_with_hygienic_substitution_store_context`: Tests handling of `__PPTMS_HYGIENIC_SUBSTITUTION__` calls with Store context
- `test_context_splicer_visit_call_with_hygienic_substitution_del_context`: Tests handling of `__PPTMS_HYGIENIC_SUBSTITUTION__` calls with Del context
- `test_context_splicer_visit_call_with_existing_mapping`: Tests reusing existing mappings for the same original name
- `test_context_splicer_visit_call_with_unknown_context`: Tests handling of unknown context types (defaults to Load)
- `test_context_splicer_visit_call_non_hygienic`: Tests handling of regular function calls (unchanged)
- `test_context_splicer_visit_non_call`: Tests handling of non-Call nodes (unchanged)

## Alignment with PPTMS Specification

This test file aligns with the PPTMS specification in several key ways:

1. **Context Splicing**:
   - Tests the `ContextSplicer` class for handling hygienic substitution calls
   - Validates proper context preservation (Load, Store, Del) during transformation
   - Ensures change tracking functionality works correctly

2. **Hygiene Enforcement**:
   - Tests hygienic substitution through `__PPTMS_HYGIENIC_SUBSTITUTION__` calls
   - Validates proper context handling for different AST node types
   - Ensures unique name generation and substitution with `__spliced_` prefix

3. **Unique Name Management**:
   - Tests the unique name mapping system for preserving variable identity
   - Validates consistent name replacement across multiple references
   - Ensures proper mapping storage and retrieval

4. **Error Handling**:
   - Tests proper handling of unknown context types (defaults to Load)
   - Validates that non-hygienic calls are left unchanged
   - Ensures non-Call nodes are processed correctly

## Test Coverage
The test suite provides comprehensive coverage of:

1. **Core Functionality**:
   - ContextSplicer initialization with default values
   - Handling of hygienic substitution calls
   - Unique name generation and mapping
   - Context preservation across different types

2. **Context Handling**:
   - Load context preservation
   - Store context preservation
   - Del context preservation
   - Unknown context handling (defaults to Load)

3. **Mapping Management**:
   - Unique name generation with `__spliced_` prefix
   - Consistent mapping for repeated references
   - Proper storage and retrieval of mappings

4. **Change Tracking**:
   - Proper tracking of changes_made flag
   - Ensuring flag remains false for unchanged nodes
   - Correctly marking changes when substitutions occur

5. **Error Handling**:
   - Non-hygienic function calls (unchanged)
   - Non-Call nodes (unchanged)
   - Unknown context types (defaults to Load)

6. **Edge Cases**:
   - Existing mapping reuse
   - Multiple context types
   - Non-matching function calls

This test file ensures the robustness of the context splicing functionality by testing all major components and their interactions, contributing to the overall reliability of the PPTMS's hygiene enforcement system.