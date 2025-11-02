# Test Documentation: test_registry_context_demo.py

## Overview
This test file demonstrates the registry context system in the PPTMS (Python Program Transformation Macro System). It shows how the `registry_context` mechanism works to isolate macro registrations and how the `MacroExpander` automatically uses the current registry context.

## Test Components

### Registry Context Demonstration
- `test_registry_context_demo`: Demonstrates how the `registry_context` works by:
  - Creating an isolated registry using `create_isolated_registry("demo_registry")`
  - Defining a macro template within the registry context using `@macro_template` decorator
  - Verifying that the template is registered in the isolated registry rather than the global registry
  - Showing proper isolation of template registrations

### MacroExpander Context Integration
- `test_macro_expander_uses_context_registry`: Tests that `MacroExpander` automatically uses the current registry context by:
  - Creating an isolated registry using `create_isolated_registry("test_expander")`
  - Defining and registering a template within the registry context
  - Creating a `MacroExpander` instance without explicitly passing a registry
  - Verifying that the expander automatically uses the context registry
  - Testing that macros defined in the context are properly expanded

## Alignment with PPTMS Specification

This test file aligns with the PPTMS specification in several key ways:

1. **Registry Context Management**:
   - Demonstrates the `registry_context` context manager for temporary registry switching
   - Shows proper isolation of macro registrations within specific contexts
   - Validates that templates are registered in the correct registry based on context

2. **Isolated Registries**:
   - Uses `create_isolated_registry()` to create separate registry environments
   - Shows how isolated registries prevent cross-context macro interference
   - Demonstrates registry naming for better organization

3. **Macro Template Registration**:
   - Uses `@macro_template` decorator within specific registry contexts
   - Shows how macros are automatically registered in the current context registry
   - Validates proper macro template definition with parameter placeholders

4. **Macro Expansion Integration**:
   - Demonstrates that `MacroExpander` automatically uses the current registry context
   - Shows seamless integration between registry context and macro expansion
   - Validates that macros registered in context are properly expandable

5. **Accumulator/Emitter Model**:
   - Uses `AST_ACCUMULATOR_BLOCK()` to enable AST emission
   - Uses `QUASI_QUOTE_BLOCK()` to emit AST nodes to the accumulator
   - Demonstrates the proper pattern for AST emission within accumulator blocks

## Test Coverage
The test suite provides coverage of:

1. **Registry Context Functionality**:
   - Context manager behavior for registry switching
   - Proper template registration in context-specific registries
   - Isolation between different registry contexts
   - Verification that global registry remains unaffected

2. **MacroExpander Integration**:
   - Automatic detection of current registry context
   - Proper macro expansion within registry contexts
   - Verification of expanded code correctness
   - Template availability within the correct context

3. **Integration Points**:
   - Registry context switching
   - Template registration within contexts
   - Macro expansion using context registries
   - AST generation and emission within macros

This demonstration test file shows how the registry context system enables modular macro development with proper isolation between different code modules, preventing naming conflicts and ensuring predictable macro behavior.