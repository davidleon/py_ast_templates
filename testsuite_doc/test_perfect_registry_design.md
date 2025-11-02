# Test Documentation: test_perfect_registry_design.py

## Overview
This test file demonstrates the perfect registry design in the PPTMS (Python Program Transformation Macro System). It showcases how modules can have their own isolated macro environments using the registry system, ensuring proper isolation and preventing cross-module macro interference.

## Test Components

### Module Registries
- `module_a_registry`: An isolated registry created for Module A using `create_isolated_registry("module_a")`
- `module_b_registry`: An isolated registry created for Module B using `create_isolated_registry("module_b")`

### Module Macros
- `add_template`: A macro template registered in Module A's registry that:
  - Takes two integer parameters (a, b)
  - Uses `@macro_template` decorator within Module A's registry context
  - Uses `AST_ACCUMULATOR_BLOCK()` and `QUASI_QUOTE_BLOCK()` for AST emission
  - Generates an assignment statement that adds the two parameters
- `multiply_template`: A macro template registered in Module B's registry that:
  - Takes two integer parameters (x, y)
  - Uses `@macro_template` decorator within Module B's registry context
  - Uses `AST_ACCUMULATOR_BLOCK()` and `QUASI_QUOTE_BLOCK()` for AST emission
  - Generates an assignment statement that multiplies the two parameters

### Demonstration Functions
- `demonstrate_isolation`: Shows proper isolation between module registries by:
  - Expanding macros within their respective registry contexts
  - Attempting to use Module A's macro in Module B's context (should fail)
  - Attempting to use Module B's macro in Module A's context (should fail)
- `demonstrate_explicit_registry_usage`: Shows how to explicitly specify which registry to use by:
  - Creating expanders with specific registry references
  - Expanding macros using the explicitly specified registries
- `demonstrate_fallback_to_global`: Shows the fallback behavior to the global registry when no context is set

## Alignment with PPTMS Specification

This test file aligns with the PPTMS specification in several key ways:

1. **Isolated Registries**:
   - Uses `create_isolated_registry()` to create separate registry environments for different modules
   - Demonstrates proper registry isolation to prevent cross-module macro interference
   - Shows how each module can have its own set of macros

2. **Registry Context Management**:
   - Uses `registry_context()` context manager to temporarily switch to specific registries
   - Demonstrates proper context switching between different module registries
   - Shows how registry contexts ensure macros are resolved in the correct environment

3. **Macro Templates**:
   - Uses `@macro_template` decorator within specific registry contexts
   - Shows how macros are registered in their respective isolated registries
   - Demonstrates proper macro template definition with parameter placeholders

4. **Accumulator/Emitter Model**:
   - Uses `AST_ACCUMULATOR_BLOCK()` to enable AST emission
   - Uses `QUASI_QUOTE_BLOCK()` to emit AST nodes to the accumulator
   - Demonstrates the proper pattern for AST emission within accumulator blocks

5. **Explicit Registry Usage**:
   - Shows how to explicitly specify which registry to use when creating a MacroExpander
   - Demonstrates the `macro_registry` parameter in MacroExpander constructor
   - Illustrates alternative to context-based registry switching

6. **Global Registry Fallback**:
   - Demonstrates the fallback behavior to the global registry when no specific context is set
   - Shows how the system maintains backward compatibility with global registry usage

## Test Coverage
The test suite provides comprehensive coverage of:

1. **Registry Isolation**:
   - Verification that macros registered in one module's registry are not accessible from another module's context
   - Proper error handling when attempting to use macros from the wrong registry context
   - Confirmation that each module maintains its own isolated macro environment

2. **Context Management**:
   - Proper switching between different registry contexts
   - Verification that macros expand correctly within their respective contexts
   - Testing of both context manager and explicit registry specification approaches

3. **Error Conditions**:
   - Appropriate error messages when macros are not found in the current registry context
   - Proper exception handling for cross-registry macro access attempts

4. **Registry Functionality**:
   - Successful macro expansion within the correct registry contexts
   - Correct AST generation and emission from macro templates
   - Proper parameter handling in macro templates

This test demonstrates the sophisticated registry system of the PPTMS, which enables modular macro development with proper isolation between different code modules, preventing naming conflicts and ensuring predictable macro behavior.