# Test Advanced Macro Class Usage Documentation

## Purpose

This test file validates the advanced usage patterns of the `@macro_template_class` decorator as specified in the PPTMS specification. It demonstrates complex state management scenarios and the encapsulation benefits that class-based macros provide for AST fragment generation.

## What it Tests

1. **Complex State Management**: Tests class-based macros that accumulate complex state (lists, dictionaries, counters) to inform AST generation.

2. **Method Chaining Patterns**: Demonstrates fluent interfaces where methods return `self` to enable method chaining for building complex configurations.

3. **Hygiene Management**: Shows proper use of `gensym` for generating unique variable names to ensure hygiene in generated code.

4. **Encapsulation Benefits**: Validates that each macro instance maintains isolated state, ensuring that different macro executions don't interfere with each other.

5. **Advanced AST Generation**: Tests generation of complex AST structures including nested loops, conditional blocks, and function definitions.

6. **Integration with Other Features**: Demonstrates how class-based macros work with structure templates, hygiene utilities, and the registry system.

## Alignment with Macro System Design

This test aligns with the PPTMS specification in the following ways:

1. **Class-Method Local State**: The tests validate the core design principle that `@macro_template_class` decorates classes whose methods manage state for single AST fragment generation.

2. **Scope and Life**: Each test demonstrates that class instances are created and consumed entirely locally within a single macro execution, enforcing clear boundaries.

3. **Non-Hygienic State Storage**: The tests show how `self.property` is used for accumulating configuration data that informs the structure of the final AST output.

4. **AST Output Coordination**: Each class implements a final method that uses accumulated state to coordinate AST generation, often by calling structure templates.

## Key Test Classes

- `DatabaseQueryBuilder`: Demonstrates complex state accumulation for generating database query AST structures with method chaining.
- `CodeGeneratorWithHygiene`: Shows proper hygiene management using `gensym` for unique variable name generation.
- `StatefulDataProcessor`: Tests complex workflow management with multiple processing steps, validation rules, and error handling.

## Key Test Functions

- `test_database_query_builder_complex_state`: Tests complex state management with method chaining for query building.
- `test_code_generator_with_hygiene`: Validates proper variable name hygiene using `gensym`.
- `test_stateful_data_processor_complex_workflow`: Tests complex workflow management with multiple processing steps.
- `test_multiple_instances_isolation`: Validates that multiple instances maintain proper state isolation.

## Conformance with Design

This test file conforms with the macro system design by:
1. Using `@macro_template_class` to organize macro logic and manage local, non-hygienic state
2. Demonstrating the encapsulation benefits where state and logic for generating one AST fragment don't interfere with others
3. Showing advanced usage patterns that go beyond simple function-based macros
4. Validating the specification's emphasis on class-based macros as "The Missing Piece" for complex AST generation
5. Demonstrating proper integration with other macro system components like structure templates and hygiene utilities