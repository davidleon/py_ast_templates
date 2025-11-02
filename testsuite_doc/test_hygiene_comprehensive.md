# Test Documentation: test_hygiene_comprehensive.py

## Overview
This test file provides comprehensive coverage testing for the hygiene module in the PPTMS (Python Program Transformation Macro System). The tests aim to achieve over 90% code coverage of the hygiene module components.

## Test Components

### UniqueName Class Tests
- `test_unique_name`: Tests the basic functionality of the UniqueName class, including creation with a prefix and string representation.
- `test_unique_name_with_empty_prefix`: Tests UniqueName creation with an empty prefix.
- `test_unique_name_id_uniqueness`: Ensures that UniqueName IDs are unique even when created with the same prefix.
- `test_unique_name_edge_cases`: Tests UniqueName with special character and numeric prefixes.

### Gensym Function Tests
- `test_gensym`: Tests the gensym function with both default and custom prefixes.
- `test_gensym_multiple_calls`: Ensures that multiple calls to gensym produce unique names.
- `test_gensym_prefix_handling`: Tests gensym with various prefix values including normal prefixes, empty strings, and None (default).

### HygienicSubstituter Tests
- `test_hygienic_substituter_init`: Tests initialization of the _HygienicSubstituter class.
- `test_hygienic_substituter_visit_name_match`: Tests the visit_Name method when the node name matches the target for substitution.
- `test_hygienic_substituter_visit_name_no_match`: Tests the visit_Name method when the node name does not match the target.
- `test_hygienic_substituter_visit_name_store_context`: Tests visit_Name with Store context.
- `test_hygienic_substituter_visit_name_del_context`: Tests visit_Name with Del context.
- `test_hygienic_substituter_generic_visit`: Tests the generic_visit method for non-Name nodes.
- `test_hygienic_substituter_visit_other_node`: Tests the visit method for other node types.

## Alignment with PPTMS Specification

This test file aligns with the PPTMS specification in several key ways:

1. **Hygiene Implementation**: Tests the core hygiene mechanism described in the specification, particularly:
   - The `gensym(prefix)` function for generating hygienic variables using `UniqueName` objects
   - The `_HygienicSubstituter` transformer that ensures proper variable substitution in generated code

2. **AST Transformation**: Tests the AST visitor pattern implementation that is fundamental to the PPTMS:
   - Context-aware node transformation (Load, Store, Del contexts)
   - Proper delegation to generic_visit for non-matching nodes

3. **Uniqueness Guarantees**: Tests the uniqueness mechanisms that underpin hygiene:
   - UUID-based ID generation for UniqueName objects
   - Prefix handling for gensym-generated names

## Coverage Achievement

The test suite is designed to achieve over 90% coverage of the hygiene module by testing:
- All public interfaces (UniqueName, gensym)
- All internal components (_HygienicSubstituter)
- Edge cases and error conditions
- All AST node context types (Load, Store, Del)

This comprehensive testing approach ensures the hygiene system functions correctly and maintains the semantic guarantees essential to the PPTMS.