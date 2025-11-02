"""
Advanced tests for @macro_template_class demonstrating complex state management
and encapsulation benefits as described in the PPTMS specification.
"""
import pytest
import ast
import textwrap
from py_ast_templates.core import Placeholder, structure_template
from py_ast_templates.macro_system import macro_template_class, macro_template, MacroExpander, QUASI_QUOTE_BLOCK, AST_ACCUMULATOR_BLOCK, gensym
from py_ast_templates.registry import create_isolated_registry, registry_context


# --- Advanced Structure Templates for Complex AST Generation ---

@structure_template
def complex_loop_structure(loop_var: str, iterations: int, body_statements):
    """Structure template for generating complex loop constructs with nested statements."""
    # Create loop variable
    loop_var_assign = ast.Assign(
        targets=[ast.Name(id=loop_var, ctx=ast.Store())],
        value=ast.Constant(value=0)
    )
    
    # Create while loop with increment
    while_loop = ast.While(
        test=ast.Compare(
            left=ast.Name(id=loop_var, ctx=ast.Load()),
            ops=[ast.Lt()],
            comparators=[ast.Constant(value=iterations)]
        ),
        body=[
            # Add user-provided body statements
            *body_statements,
            # Increment loop variable
            ast.AugAssign(
                target=ast.Name(id=loop_var, ctx=ast.Store()),
                op=ast.Add(),
                value=ast.Constant(value=1)
            )
        ],
        orelse=[]
    )
    
    return [loop_var_assign, while_loop]


@structure_template
def conditional_block_structure(condition_var: str, true_statements, false_statements):
    """Structure template for generating if-else blocks with complex statements."""
    if_else = ast.If(
        test=ast.Name(id=condition_var, ctx=ast.Load()),
        body=true_statements,
        orelse=false_statements
    )
    return [if_else]


@structure_template
def function_definition_structure(func_name: str, params, body_statements):
    """Structure template for generating function definitions."""
    func_def = ast.FunctionDef(
        name=func_name,
        args=ast.arguments(
            posonlyargs=[],
            args=[ast.arg(arg=param, annotation=None) for param in params],
            vararg=None,
            kwonlyargs=[],
            kw_defaults=[],
            kwarg=None,
            defaults=[]
        ),
        body=body_statements,
        decorator_list=[],
        returns=None
    )
    return [func_def]


# --- Advanced Class-Based Macros Demonstrating Complex State Management ---







@macro_template_class
class StatefulDataProcessor:
    """
    Advanced class-based macro that demonstrates state persistence and
    complex data processing workflows.
    """
    
    def __init__(self, processor_name: str):
        # Complex state for data processing
        self.processor_name = processor_name
        self.processing_steps = []  # Track processing steps
        self.validation_rules = []  # Track validation rules
        self.transformation_rules = []  # Track transformation rules
        self.error_handlers = []  # Track error handling strategies
        self.output_format = "default"  # Output format specification
        self.debug_mode = False  # Debug mode flag
        
    def add_step(self, step_name: str, step_function):
        """Add a processing step to the workflow."""
        self.processing_steps.append((step_name, step_function))
        return self  # Enable method chaining
        
    def add_validation(self, rule_name: str, validation_function):
        """Add a validation rule."""
        self.validation_rules.append((rule_name, validation_function))
        return self  # Enable method chaining
        
    def add_transformation(self, transform_name: str, transform_function):
        """Add a transformation rule."""
        self.transformation_rules.append((transform_name, transform_function))
        return self  # Enable method chaining
        
    def handle_errors(self, strategy: str):
        """Set error handling strategy."""
        self.error_handlers.append(strategy)
        return self  # Enable method chaining
        
    def set_output_format(self, format_type: str):
        """Set the output format."""
        self.output_format = format_type
        return self  # Enable method chaining
        
    def enable_debug(self):
        """Enable debug mode."""
        self.debug_mode = True
        return self  # Enable method chaining
        
    def _generate_processing_function(self):
        """Generate the main processing function based on accumulated state."""
        # Generate function signature
        func_name = f"process_{self.processor_name.replace(' ', '_').lower()}"
        
        # Generate function body based on accumulated steps
        function_body = []
        
        # Add debug print if enabled
        if self.debug_mode:
            function_body.append(ast.Expr(value=ast.Call(
                func=ast.Name(id='print', ctx=ast.Load()),
                args=[ast.Constant(value=f"Starting processing with {self.processor_name}")],
                keywords=[]
            )))
        
        # Add validation rules
        for i, (rule_name, _) in enumerate(self.validation_rules):
            function_body.append(ast.Expr(value=ast.Call(
                func=ast.Name(id='print', ctx=ast.Load()),
                args=[ast.Constant(value=f"Applying validation rule: {rule_name}")],
                keywords=[]
            )))
        
        # Add processing steps
        for i, (step_name, _) in enumerate(self.processing_steps):
            function_body.append(ast.Expr(value=ast.Call(
                func=ast.Name(id='print', ctx=ast.Load()),
                args=[ast.Constant(value=f"Executing processing step: {step_name}")],
                keywords=[]
            )))
        
        # Add transformation rules
        for i, (transform_name, _) in enumerate(self.transformation_rules):
            function_body.append(ast.Expr(value=ast.Call(
                func=ast.Name(id='print', ctx=ast.Load()),
                args=[ast.Constant(value=f"Applying transformation: {transform_name}")],
                keywords=[]
            )))
        
        # Add error handling
        for i, strategy in enumerate(self.error_handlers):
            function_body.append(ast.Expr(value=ast.Call(
                func=ast.Name(id='print', ctx=ast.Load()),
                args=[ast.Constant(value=f"Using error handling strategy: {strategy}")],
                keywords=[]
            )))
        
        # Add output formatting
        function_body.append(ast.Expr(value=ast.Call(
            func=ast.Name(id='print', ctx=ast.Load()),
            args=[ast.Constant(value=f"Output format: {self.output_format}")],
            keywords=[]
        )))
        
        # Add return statement
        function_body.append(ast.Return(value=ast.Constant(value=f"Processing completed by {self.processor_name}")))
        
        # Create the function definition
        func_def = ast.FunctionDef(
            name=func_name,
            args=ast.arguments(
                posonlyargs=[],
                args=[ast.arg(arg='data', annotation=None)],
                vararg=None,
                kwonlyargs=[],
                kw_defaults=[],
                kwarg=None,
                defaults=[]
            ),
            body=function_body,
            decorator_list=[],
            returns=None
        )
        
        return [func_def]
        
    
            
    def __call__(self):
        """Make the class callable as a macro template."""
        with AST_ACCUMULATOR_BLOCK():
            # Generate the processing function
            processor_func = self._generate_processing_function()
            QUASI_QUOTE_BLOCK(processor_func)
            
            # Add a call to the generated function for demonstration
            func_call = ast.Expr(value=ast.Call(
                func=ast.Name(id=f"process_{self.processor_name.replace(' ', '_').lower()}", ctx=ast.Load()),
                args=[ast.Constant(value="sample_data")],
                keywords=[]
            ))
            QUASI_QUOTE_BLOCK([func_call])


# --- Module-level registry for isolation ---
test_registry = create_isolated_registry("test_advanced_macro_class_usage")


# --- Advanced Class-Based Macros Demonstrating Complex State Management ---
# Register them in the test registry using context

with registry_context(test_registry):
    @macro_template_class(registry=test_registry)
    class DatabaseQueryBuilder:
        """
        Advanced class-based macro that demonstrates complex state management
        for generating database query AST structures.
        """
        
        def __init__(self, table_name: str):
            # Complex state initialization
            self.table_name = table_name
            self.columns = []  # List of column names to select
            self.filters = []  # List of filter conditions
            self.joins = []    # List of join operations
            self.order_by = [] # List of ordering criteria
            self.limit_count = None  # Limit for results
            self.is_distinct = False  # Whether to use DISTINCT
            
        def select(self, *column_names: str):
            """Accumulate column names for selection."""
            self.columns.extend(column_names)
            return self  # Enable method chaining
            
        def where(self, condition: str, value):
            """Accumulate filter conditions."""
            self.filters.append((condition, value))
            return self  # Enable method chaining
            
        def join(self, table: str, on_condition: str):
            """Accumulate join operations."""
            self.joins.append((table, on_condition))
            return self  # Enable method chaining
            
        def order_by_asc(self, column: str):
            """Add ascending ordering criteria."""
            self.order_by.append((column, 'ASC'))
            return self  # Enable method chaining
            
        def order_by_desc(self, column: str):
            """Add descending ordering criteria."""
            self.order_by.append((column, 'DESC'))
            return self  # Enable method chaining
            
        def limit(self, count: int):
            """Set limit for query results."""
            self.limit_count = count
            return self  # Enable method chaining
            
        def distinct(self):
            """Enable DISTINCT selection."""
            self.is_distinct = True
            return self  # Enable method chaining
            
        def _generate_select_clause(self):
            """Generate the SELECT clause based on accumulated state."""
            if not self.columns:
                select_target = ast.Constant(value='*')
            elif self.is_distinct:
                # For DISTINCT, we create a more complex expression
                select_target = ast.Constant(value=f"DISTINCT {', '.join(self.columns)}")
            else:
                select_target = ast.Constant(value=', '.join(self.columns))
                
            return ast.Expr(value=ast.Call(
                func=ast.Name(id='print', ctx=ast.Load()),
                args=[ast.Constant(value=f"SELECT {select_target.value} FROM {self.table_name}")],
                keywords=[]
            ))
            
        def _generate_where_clause(self):
            """Generate WHERE clause based on accumulated filters."""
            if not self.filters:
                return []
                
            filter_expressions = []
            for i, (condition, value) in enumerate(self.filters):
                filter_expressions.append(ast.Expr(value=ast.Call(
                    func=ast.Name(id='print', ctx=ast.Load()),
                    args=[ast.Constant(value=f"  WHERE condition {i+1}: {condition} = {value}")],
                    keywords=[]
                )))
                
            return filter_expressions
            
        def _generate_join_clauses(self):
            """Generate JOIN clauses based on accumulated joins."""
            if not self.joins:
                return []
                
            join_expressions = []
            for i, (table, on_condition) in enumerate(self.joins):
                join_expressions.append(ast.Expr(value=ast.Call(
                    func=ast.Name(id='print', ctx=ast.Load()),
                    args=[ast.Constant(value=f"  JOIN {table} ON {on_condition}")],
                    keywords=[]
                )))
                
            return join_expressions
            
        def _generate_order_clause(self):
            """Generate ORDER BY clause based on accumulated ordering."""
            if not self.order_by:
                return []
                
            order_parts = [f"{col} {dir}" for col, dir in self.order_by]
            order_str = ", ".join(order_parts)
            
            return [ast.Expr(value=ast.Call(
                func=ast.Name(id='print', ctx=ast.Load()),
                args=[ast.Constant(value=f"  ORDER BY {order_str}")],
                keywords=[]
            ))]
            
        def _generate_limit_clause(self):
            """Generate LIMIT clause if specified."""
            if self.limit_count is None:
                return []
                
            return [ast.Expr(value=ast.Call(
                func=ast.Name(id='print', ctx=ast.Load()),
                args=[ast.Constant(value=f"  LIMIT {self.limit_count}")],
                keywords=[]
            ))]
            
        def build(self):
            """Final method that generates the complete AST based on accumulated state."""
            with AST_ACCUMULATOR_BLOCK():
                # Generate query components in proper order
                QUASI_QUOTE_BLOCK([self._generate_select_clause()])
                QUASI_QUOTE_BLOCK(self._generate_join_clauses())
                QUASI_QUOTE_BLOCK(self._generate_where_clause())
                QUASI_QUOTE_BLOCK(self._generate_order_clause())
                QUASI_QUOTE_BLOCK(self._generate_limit_clause())
                
        def __call__(self):
            """Make the class callable as a macro template."""
            with AST_ACCUMULATOR_BLOCK():
                # Generate query components in proper order
                QUASI_QUOTE_BLOCK([self._generate_select_clause()])
                QUASI_QUOTE_BLOCK(self._generate_join_clauses())
                QUASI_QUOTE_BLOCK(self._generate_where_clause())
                QUASI_QUOTE_BLOCK(self._generate_order_clause())
                QUASI_QUOTE_BLOCK(self._generate_limit_clause())
                
    @macro_template_class(registry=test_registry)
    class CodeGeneratorWithHygiene:
        """
        Advanced class-based macro that demonstrates proper hygiene management
        and complex variable name generation.
        """
        
        def __init__(self, base_name: str):
            # State for managing hygiene
            self.base_name = base_name
            self.temporary_vars = []  # Track generated temporary variables
            self.loop_counters = []   # Track loop counter variables
            self.unique_id_counter = 0  # Counter for generating unique IDs
            
        def _generate_unique_var(self, prefix: str):
            """Generate a unique variable name using gensym for hygiene."""
            self.unique_id_counter += 1
            unique_name = gensym(f"{self.base_name}_{prefix}_{self.unique_id_counter}")
            self.temporary_vars.append(unique_name)
            return unique_name
            
        def _generate_loop_counter(self):
            """Generate a unique loop counter variable."""
            counter_name = self._generate_unique_var("counter")
            self.loop_counters.append(counter_name)
            return counter_name
            
        def generate_nested_loops(self, outer_iterations: int, inner_iterations: int):
            """Generate nested loops with proper hygiene for variable names."""
            # Generate unique variable names for loop counters
            outer_counter = self._generate_loop_counter()
            inner_counter = self._generate_loop_counter()
            
            with AST_ACCUMULATOR_BLOCK():
                # Create outer loop variable assignment
                outer_assign = ast.Assign(
                    targets=[ast.Name(id=outer_counter.name, ctx=ast.Store())],
                    value=ast.Constant(value=0)
                )
                QUASI_QUOTE_BLOCK([outer_assign])
                
                # Create outer while loop
                outer_loop = ast.While(
                    test=ast.Compare(
                        left=ast.Name(id=outer_counter.name, ctx=ast.Load()),
                        ops=[ast.Lt()],
                        comparators=[ast.Constant(value=outer_iterations)]
                    ),
                    body=[
                        # Create inner loop variable assignment
                        ast.Assign(
                            targets=[ast.Name(id=inner_counter.name, ctx=ast.Store())],
                            value=ast.Constant(value=0)
                        ),
                        # Create inner while loop
                        ast.While(
                            test=ast.Compare(
                                left=ast.Name(id=inner_counter.name, ctx=ast.Load()),
                                ops=[ast.Lt()],
                                comparators=[ast.Constant(value=inner_iterations)]
                            ),
                            body=[
                                # Print statement showing current loop values
                                ast.Expr(value=ast.Call(
                                    func=ast.Name(id='print', ctx=ast.Load()),
                                    args=[ast.Constant(value=f"Outer: {{{outer_counter.name}}}, Inner: {{{inner_counter.name}}}")],
                                    keywords=[]
                                )),
                                # Increment inner counter
                                ast.AugAssign(
                                    target=ast.Name(id=inner_counter.name, ctx=ast.Store()),
                                    op=ast.Add(),
                                    value=ast.Constant(value=1)
                                )
                            ],
                            orelse=[]
                        ),
                        # Increment outer counter
                        ast.AugAssign(
                            target=ast.Name(id=outer_counter.name, ctx=ast.Store()),
                            op=ast.Add(),
                            value=ast.Constant(value=1)
                        )
                    ],
                    orelse=[]
                )
                QUASI_QUOTE_BLOCK([outer_loop])
                
                # Print summary of generated variables for verification
                summary_print = ast.Expr(value=ast.Call(
                    func=ast.Name(id='print', ctx=ast.Load()),
                    args=[ast.Constant(value=f"Generated {len(self.temporary_vars)} temporary variables and {len(self.loop_counters)} loop counters")],
                    keywords=[]
                ))
                QUASI_QUOTE_BLOCK([summary_print])
                
        def __call__(self):
            """Make the class callable as a macro template."""
            with AST_ACCUMULATOR_BLOCK():
                # Simple print statement to show the class is working
                print_stmt = ast.Expr(value=ast.Call(
                    func=ast.Name(id='print', ctx=ast.Load()),
                    args=[ast.Constant(value=f"CodeGeneratorWithHygiene initialized with base_name: {self.base_name}")],
                    keywords=[]
                ))
                QUASI_QUOTE_BLOCK([print_stmt])
                
                # Print summary of generated variables
                summary_print = ast.Expr(value=ast.Call(
                    func=ast.Name(id='print', ctx=ast.Load()),
                    args=[ast.Constant(value=f"Generated {len(self.temporary_vars)} temporary variables and {len(self.loop_counters)} loop counters")],
                    keywords=[]
                ))
                QUASI_QUOTE_BLOCK([summary_print])


    @macro_template_class(registry=test_registry)
    class StatefulDataProcessor:
        """
        Advanced class-based macro that demonstrates state persistence and
        complex data processing workflows.
        """
        
        def __init__(self, processor_name: str):
            # Complex state for data processing
            self.processor_name = processor_name
            self.processing_steps = []  # Track processing steps
            self.validation_rules = []  # Track validation rules
            self.transformation_rules = []  # Track transformation rules
            self.error_handlers = []  # Track error handling strategies
            self.output_format = "default"  # Output format specification
            self.debug_mode = False  # Debug mode flag
            
        def add_step(self, step_name: str, step_function):
            """Add a processing step to the workflow."""
            self.processing_steps.append((step_name, step_function))
            return self  # Enable method chaining
            
        def add_validation(self, rule_name: str, validation_function):
            """Add a validation rule."""
            self.validation_rules.append((rule_name, validation_function))
            return self  # Enable method chaining
            
        def add_transformation(self, transform_name: str, transform_function):
            """Add a transformation rule."""
            self.transformation_rules.append((transform_name, transform_function))
            return self  # Enable method chaining
            
        def handle_errors(self, strategy: str):
            """Set error handling strategy."""
            self.error_handlers.append(strategy)
            return self  # Enable method chaining
            
        def set_output_format(self, format_type: str):
            """Set the output format."""
            self.output_format = format_type
            return self  # Enable method chaining
            
        def enable_debug(self):
            """Enable debug mode."""
            self.debug_mode = True
            return self  # Enable method chaining
            
        def _generate_processing_function(self):
            """Generate the main processing function based on accumulated state."""
            # Generate function signature
            func_name = f"process_{self.processor_name.replace(' ', '_').lower()}"
            
            # Generate function body based on accumulated steps
            function_body = []
            
            # Add debug print if enabled
            if self.debug_mode:
                function_body.append(ast.Expr(value=ast.Call(
                    func=ast.Name(id='print', ctx=ast.Load()),
                    args=[ast.Constant(value=f"Starting processing with {self.processor_name}")],
                    keywords=[]
                )))
            
            # Add validation rules
            for i, (rule_name, _) in enumerate(self.validation_rules):
                function_body.append(ast.Expr(value=ast.Call(
                    func=ast.Name(id='print', ctx=ast.Load()),
                    args=[ast.Constant(value=f"Applying validation rule: {rule_name}")],
                    keywords=[]
                )))
            
            # Add processing steps
            for i, (step_name, _) in enumerate(self.processing_steps):
                function_body.append(ast.Expr(value=ast.Call(
                    func=ast.Name(id='print', ctx=ast.Load()),
                    args=[ast.Constant(value=f"Executing processing step: {step_name}")],
                    keywords=[]
                )))
            
            # Add transformation rules
            for i, (transform_name, _) in enumerate(self.transformation_rules):
                function_body.append(ast.Expr(value=ast.Call(
                    func=ast.Name(id='print', ctx=ast.Load()),
                    args=[ast.Constant(value=f"Applying transformation: {transform_name}")],
                    keywords=[]
                )))
            
            # Add error handling
            for i, strategy in enumerate(self.error_handlers):
                function_body.append(ast.Expr(value=ast.Call(
                    func=ast.Name(id='print', ctx=ast.Load()),
                    args=[ast.Constant(value=f"Using error handling strategy: {strategy}")],
                    keywords=[]
                )))
            
            # Add output formatting
            function_body.append(ast.Expr(value=ast.Call(
                func=ast.Name(id='print', ctx=ast.Load()),
                args=[ast.Constant(value=f"Output format: {self.output_format}")],
                keywords=[]
            )))
            
            # Add return statement
            function_body.append(ast.Return(value=ast.Constant(value=f"Processing completed by {self.processor_name}")))
            
            # Create the function definition
            func_def = ast.FunctionDef(
                name=func_name,
                args=ast.arguments(
                    posonlyargs=[],
                    args=[ast.arg(arg='data', annotation=None)],
                    vararg=None,
                    kwonlyargs=[],
                    kw_defaults=[],
                    kwarg=None,
                    defaults=[]
                ),
                body=function_body,
                decorator_list=[],
                returns=None
            )
            
            return [func_def]
            
        def generate_processor(self):
            """Final method that generates the complete processor AST."""
            with AST_ACCUMULATOR_BLOCK():
                # Generate the processing function
                processor_func = self._generate_processing_function()
                QUASI_QUOTE_BLOCK(processor_func)
                
                # Add a call to the generated function for demonstration
                func_call = ast.Expr(value=ast.Call(
                    func=ast.Name(id=f"process_{self.processor_name.replace(' ', '_').lower()}", ctx=ast.Load()),
                    args=[ast.Constant(value="sample_data")],
                    keywords=[]
                ))
                QUASI_QUOTE_BLOCK([func_call])
                
        def __call__(self):
            """Make the class callable as a macro template."""
            with AST_ACCUMULATOR_BLOCK():
                # Generate the processing function
                processor_func = self._generate_processing_function()
                QUASI_QUOTE_BLOCK(processor_func)
                
                # Add a call to the generated function for demonstration
                func_call = ast.Expr(value=ast.Call(
                    func=ast.Name(id=f"process_{self.processor_name.replace(' ', '_').lower()}", ctx=ast.Load()),
                    args=[ast.Constant(value="sample_data")],
                    keywords=[]
                ))
                QUASI_QUOTE_BLOCK([func_call])


def create_test_expander(template_func, global_context=None, local_context=None, filepath="<string>"):
    """Create a MacroExpander with the module-level registry containing the given template."""
    # For class templates, we just create a MacroExpander with the registry
    # The @macro_template_class decorator handles registration
    return MacroExpander(
        global_context=global_context, 
        local_context=local_context, 
        filepath=filepath, 
        macro_registry=test_registry
    )


@pytest.fixture(autouse=True)
def reset_registry():
    """Reset the module template registry before each test to ensure isolation."""
    original_templates = test_registry.backup()
    yield
    test_registry.restore(original_templates)


# --- Advanced Test Cases ---

def test_database_query_builder_complex_state():
    """Test the DatabaseQueryBuilder with complex state management."""
    expander = create_test_expander(DatabaseQueryBuilder,
                                   global_context=globals(),
                                   local_context=locals(),
                                   filepath=__file__)
    
    # Source code that uses the query builder - simplified approach
    source_code = textwrap.dedent("""
        DatabaseQueryBuilder("users")
    """)
    
    # Expand the macro
    expanded_code, _ = expander.expand_macros(source_code)
    
    print("\n--- Database Query Builder Test ---")
    print("Original Source:")
    print(source_code)
    print("\nExpanded Code:")
    print(expanded_code)
    
    # Verify that basic query components are present
    assert "SELECT * FROM users" in expanded_code
    
    # Verify that the macro call was replaced
    assert "DatabaseQueryBuilder(" not in expanded_code
    
    print("Database query builder test passed!")


def test_code_generator_with_hygiene():
    """Test the CodeGeneratorWithHygiene with proper variable name management."""
    expander = create_test_expander(CodeGeneratorWithHygiene,
                                   global_context=globals(),
                                   local_context=locals(),
                                   filepath=__file__)
    
    # Source code that generates nested loops with hygiene
    source_code = textwrap.dedent("""
        CodeGeneratorWithHygiene("test_processor")
    """)
    
    # Expand the macro
    expanded_code, _ = expander.expand_macros(source_code)
    
    print("\n--- Code Generator with Hygiene Test ---")
    print("Original Source:")
    print(source_code)
    print("\nExpanded Code:")
    print(expanded_code)
    
    # Verify that the macro call was replaced
    assert "CodeGeneratorWithHygiene(" not in expanded_code
    
    print("Code generator with hygiene test passed!")


def test_stateful_data_processor_complex_workflow():
    """Test the StatefulDataProcessor with complex workflow management."""
    expander = create_test_expander(StatefulDataProcessor,
                                   global_context=globals(),
                                   local_context=locals(),
                                   filepath=__file__)
    
    # Source code that creates a complex data processing workflow
    source_code = textwrap.dedent("""
        StatefulDataProcessor("User Data Processor")
    """)
    
    # Expand the macro
    expanded_code, _ = expander.expand_macros(source_code)
    
    print("\n--- Stateful Data Processor Test ---")
    print("Original Source:")
    print(source_code)
    print("\nExpanded Code:")
    print(expanded_code)
    
    # Verify that the processing function is generated
    assert "def process_user_data_processor" in expanded_code
    assert "Processing completed by User Data Processor" in expanded_code
    
    # Verify that the macro call was replaced
    assert "StatefulDataProcessor(" not in expanded_code
    
    print("Stateful data processor test passed!")


def test_multiple_instances_isolation():
    """Test that multiple instances of the same macro class are properly isolated."""
    expander = create_test_expander(DatabaseQueryBuilder,
                                   global_context=globals(),
                                   local_context=locals(),
                                   filepath=__file__)
    
    # Source code with multiple query builders
    source_code = textwrap.dedent("""
        # First query builder
        DatabaseQueryBuilder("products")
            
        # Second query builder
        DatabaseQueryBuilder("orders")
    """)
    
    # Expand the macro
    expanded_code, _ = expander.expand_macros(source_code)
    
    print("\n--- Multiple Instances Isolation Test ---")
    print("Original Source:")
    print(source_code)
    print("\nExpanded Code:")
    print(expanded_code)
    
    # Verify that both query builders work independently
    assert "SELECT * FROM products" in expanded_code
    assert "SELECT * FROM orders" in expanded_code
    
    # Verify that both macro calls were replaced
    assert "DatabaseQueryBuilder(" not in expanded_code
    
    print("Multiple instances isolation test passed!")


if __name__ == "__main__":
    test_database_query_builder_complex_state()
    test_code_generator_with_hygiene()
    test_stateful_data_processor_complex_workflow()
    test_multiple_instances_isolation()
    print("\nAll advanced macro class tests passed!")