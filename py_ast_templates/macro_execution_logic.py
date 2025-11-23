import ast
from typing import List, Any, Dict, Tuple, Union, Callable

from .context import MacroContext
from .quoting import _evaluate_ast_node
from .registry import TemplateMacroRegistry
from .core import ast_template, structure_template

# Avoid importing from macro_helpers to prevent circular dependencies
# Instead, we'll use the expander's helper instances
import copy

class _MacroExecutionLogic:
    def __init__(self, expander_instance: 'MacroExpander'):
        self.expander = expander_instance

    def prepare_execution_environment(self, macro_func: Callable, user_args: Dict[str, Any], macro_def_lineno: int = 0) -> Dict[str, Any]:
        """
        Prepares the execution environment (globals dictionary) for a macro function.
        """
        # Use effective contexts if they were passed to expand_macros
        effective_global_context = getattr(self.expander, '_effective_global_context', self.expander.global_context)
        effective_local_context = getattr(self.expander, '_effective_local_context', self.expander.local_context)
        
        # Use the effective global context directly to maintain state between macro calls
        exec_globals = effective_global_context if effective_global_context is not None else {}
        
        # Add local context (but don't copy it since it might be part of the global context)
        if effective_local_context:
            exec_globals.update(effective_local_context)
        
        # Add user arguments (highest precedence)
        if user_args:
            exec_globals.update(user_args)
        
        # Add required built-ins and utilities
        exec_globals.update({
            'ast': ast,
            'gensym': self.expander.gensym, # Use expander's gensym
            'UniqueName': self.expander.UniqueName, # Use expander's UniqueName
            'Placeholder': self.expander.Placeholder, # Use expander's Placeholder
            'macro_template': self.expander.macro_template,
            'macro_template_class': self.expander.macro_template_class,
            '_pptms_qqb_internal_call': self.expander._pptms_qqb_internal_call,
            '__builtins__': __builtins__,
            'get_global_macro_context': self.expander.get_global_macro_context,
            'quasi_quote_literal': self.expander.quasi_quote_literal,
            'ManipulableASTNodes': self.expander.ManipulableASTNodes,
            'enhance': self.expander.enhance,
            'apply_line_number_preservation': lambda node, info, offset=0: node,  # Placeholder for line preservation
            'ast_template': ast_template,
            'structure_template': structure_template,
        })
            
        # Create and add the macro context
        original_location = self.expander.SourceLocation(filename=self.expander.filepath, lineno=0, col_offset=0) # Placeholder
        if 'call_node' in user_args: # A special argument that ExpansionTracer should add
            call_node = user_args['call_node']
            original_location = self.expander.SourceLocation(filename=self.expander.filepath, lineno=call_node.lineno, col_offset=call_node.col_offset)
        
        # Import the correct MacroContext from debug module
        from .debug import MacroContext as DebugMacroContext
        macro_context = DebugMacroContext(
            original_location=original_location,
            macro_args=user_args,
            source_code=self.expander.source_code
        )
        
        if macro_def_lineno > 0:
            macro_context._offset_lines = macro_def_lineno

        if hasattr(self.expander, 'debug_mode') and self.expander.debug_mode:
            try:
                from .debugging_extension import macro_debugger
                debug_file = macro_debugger.get_debug_file("current_expansion")
                if debug_file:
                    header_lines = macro_debugger.get_line_offset(debug_file)
                    macro_context._debug_header_offset = header_lines
            except Exception:
                pass
        elif hasattr(self.expander, 'direct_ast_debug') and self.expander.direct_ast_debug:
            pass

        exec_globals['__macro_context__'] = macro_context

        for macro_name, macro_info in self.expander.macro_registry.templates.items():
            if 'func' in macro_info and callable(macro_info['func']):
                exec_globals[macro_name] = macro_info['func']
            elif 'cls' in macro_info and callable(macro_info['cls']):
                exec_globals[macro_name] = macro_info['cls']

        self.expander._current_macro_exec_globals = exec_globals
        
        from .quoting import QUASI_QUOTE_BLOCK
        
        # Track the current line in generated code
        if not hasattr(self.expander, '_qqb_generated_line_counter'):
            self.expander._qqb_generated_line_counter = 1
        
        # Create a wrapper that records source map entries
        def qqb_wrapper(arg_node, _source_line=None):
            # Record the current accumulator size before adding nodes
            start_index = len(self.expander.current_macro_accumulator)
            
            # Call the actual QUASI_QUOTE_BLOCK
            QUASI_QUOTE_BLOCK(arg_node, self.expander.current_macro_accumulator, exec_globals, _source_line=_source_line)
            
            # Record source map entries for the newly added nodes
            macro_name = exec_globals.get('__current_macro_name__', 'unknown_macro')
            macro_def_file = exec_globals.get('__current_macro_def_file__', self.expander.filepath)
            
            # Calculate how many nodes were added
            end_index = len(self.expander.current_macro_accumulator)
            
            # For each newly added top-level node
            for i in range(start_index, end_index):
                node = self.expander.current_macro_accumulator[i]
                
                # Collect all unique line numbers from this AST subtree
                lines_in_node = set()
                for ast_node in ast.walk(node):
                    if hasattr(ast_node, 'lineno'):
                        lines_in_node.add(ast_node.lineno)
                
                # Sort the lines to process them in order
                for template_line in sorted(lines_in_node):
                    # Map this template line to the current generated line
                    generated_line = self.expander._qqb_generated_line_counter
                    
                    # Record the mapping
                    self.expander.macro_call_locations.append((
                        generated_line,
                        macro_def_file,
                        template_line,
                        macro_name
                    ))
                    
                    # Increment for next line
                    self.expander._qqb_generated_line_counter += 1
        
        exec_globals['QUASI_QUOTE_BLOCK'] = qqb_wrapper
        exec_globals['acc'] = self.expander.current_macro_accumulator
        exec_globals['_pptms_qqb_internal_call'] = self.expander._pptms_qqb_internal_call
        exec_globals['_handle_function_call_arg'] = self.expander._handle_function_call_arg
        exec_globals['_handle_list_arg'] = self.expander._handle_list_arg
        exec_globals['_handle_name_arg'] = self.expander._handle_name_arg
        exec_globals['_handle_ast_node_arg'] = self.expander._handle_ast_node_arg
        
        def _auto_emit_structure_template(template_func, *args, **kwargs):
            result = template_func(*args, **kwargs)
            if isinstance(result, list) and all(isinstance(x, ast.AST) for x in result):
                self.expander.current_macro_accumulator.extend(result)
                return None
            else:
                return result
        
        exec_globals['_auto_emit_structure_template'] = _auto_emit_structure_template
        
        return exec_globals

    def safe_eval(self, node: ast.AST, globals_dict: Dict[str, Any] = None) -> Any:
        """
        Safely evaluate an AST node with limited capabilities to prevent dangerous operations.
        """
        if globals_dict is None:
            globals_dict = self.expander._current_macro_exec_globals if hasattr(self.expander, '_current_macro_exec_globals') else {}
        
        allowed_nodes = (ast.Constant, ast.Name, ast.List, ast.Tuple, ast.Dict, ast.Set, 
                        ast.BinOp, ast.UnaryOp, ast.Compare, ast.BoolOp, ast.IfExp)
        
        if not isinstance(node, allowed_nodes):
            raise ValueError(f"Unsafe AST node type: {type(node).__name__}")
        
        if not hasattr(node, 'lineno'):
            node.lineno = 1
            node.col_offset = 0
        
        try:
            ast.fix_missing_locations(node)
            code = compile(ast.Expression(body=node), '<macro_eval>', 'eval')
            safe_builtins = {k: v for k, v in __builtins__.items() 
                           if k in ['len', 'max', 'min', 'sum', 'abs', 'round', 'int', 'float', 'str', 'bool', 'list', 'dict', 'tuple', 'range', 'enumerate', 'zip', 'map', 'filter', 'all', 'any', 'isinstance', 'issubclass', 'hasattr', 'getattr', 'setattr', 'id', 'type', 'sorted', 'reversed']}
            
            return eval(code, {'__builtins__': safe_builtins}, globals_dict)
        except Exception as e:
            raise ValueError(f"Error evaluating AST node: {e}")

    def find_accumulator_block_body(self, macro_func_def: ast.FunctionDef, macro_name: str) -> List[ast.AST]:
        """
        Finds the body of the AST_ACCUMULATOR_BLOCK within a macro function's AST.
        """
        accumulator_block_body = None
        for node in macro_func_def.body:
            if isinstance(node, ast.With):
                for item in node.items:
                    if (isinstance(item.context_expr, ast.Name) and item.context_expr.id == 'AST_ACCUMULATOR_BLOCK') or \
                       (isinstance(item.context_expr, ast.Call) and isinstance(item.context_expr.func, ast.Name) and item.context_expr.func.id == 'AST_ACCUMULATOR_BLOCK'):
                        accumulator_block_body = node.body
                        break
                if accumulator_block_body:
                    break
        
        if not accumulator_block_body:
            raise RuntimeError(f"AST_ACCUMULATOR_BLOCK not found in macro '{macro_name}'")
        return accumulator_block_body

    def process_pre_accumulator_assignments(self, macro_func_def: ast.FunctionDef, exec_globals: Dict[str, Any], macro_name: str):
        """
        Processes statements that appear before the AST_ACCUMULATOR_BLOCK in a macro function.
        """
        accumulator_with_node = None
        for node in macro_func_def.body:
            if isinstance(node, ast.With):
                for item in node.items:
                    if (isinstance(item.context_expr, ast.Name) and item.context_expr.id == 'AST_ACCUMULATOR_BLOCK') or \
                       (isinstance(item.context_expr, ast.Call) and isinstance(item.context_expr.func, ast.Name) and item.context_expr.func.id == 'AST_ACCUMULATOR_BLOCK'):
                        accumulator_with_node = node
                        break
                if accumulator_with_node:
                    break

        pre_accumulator_stmts = []
        for node in macro_func_def.body:
            if node is accumulator_with_node:
                break
            pre_accumulator_stmts.append(node)
        
        if pre_accumulator_stmts:
            try:
                class DecoratorTransformer(ast.NodeTransformer):
                    def visit_FunctionDef(self, node):
                        new_decorators = []
                        template_decorator = None
                        
                        for decorator in node.decorator_list:
                            is_template = False
                            if isinstance(decorator, ast.Name) and decorator.id in ('ast_template', 'structure_template'):
                                is_template = True
                                template_decorator = decorator
                            elif isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Name) and decorator.func.id in ('ast_template', 'structure_template'):
                                is_template = True
                                template_decorator = decorator
                            
                            if not is_template:
                                new_decorators.append(decorator)
                        
                        if template_decorator:
                            node.decorator_list = new_decorators
                            
                            try:
                                source_code = ast.unparse(node)
                            except Exception:
                                source_code = ""
                            
                            source_assign = ast.Assign(
                                targets=[ast.Attribute(
                                    value=ast.Name(id=node.name, ctx=ast.Load()),
                                    attr='_original_source',
                                    ctx=ast.Store()
                                )],
                                value=ast.Constant(value=source_code)
                            )
                            ast.copy_location(source_assign, node)
                            
                            decorator_call = ast.Call(
                                func=template_decorator.func if isinstance(template_decorator, ast.Call) else template_decorator,
                                args=[ast.Name(id=node.name, ctx=ast.Load())] + (template_decorator.args if isinstance(template_decorator, ast.Call) else []),
                                keywords=template_decorator.keywords if isinstance(template_decorator, ast.Call) else []
                            )
                            
                            decorate_assign = ast.Assign(
                                targets=[ast.Name(id=node.name, ctx=ast.Store())],
                                value=decorator_call
                            )
                            ast.copy_location(decorate_assign, node)
                            
                            return [node, source_assign, decorate_assign]
                        
                        return self.generic_visit(node)
                    
                    def generic_visit(self, node):
                        """
                        Override generic_visit to handle potentially malformed AST nodes more safely.
                        """
                        # Check if the node is actually an AST node before processing
                        if not isinstance(node, ast.AST):
                            # If it's not an AST node (e.g., it's a list), return as-is
                            return node
                        
                        for field, old_value in ast.iter_fields(node):
                            old_value = getattr(node, field)
                            if isinstance(old_value, list):
                                # Recursively visit each node in the list, but handle non-AST objects safely
                                new_values = []
                                for value in old_value:
                                    if isinstance(value, ast.AST):
                                        new_value = self.visit(value)
                                        if new_value is None:
                                            continue
                                        elif isinstance(new_value, list):
                                            new_values.extend(new_value)
                                        else:
                                            new_values.append(new_value)
                                    else:
                                        # If it's not an AST node, keep the original value
                                        new_values.append(value)
                                setattr(node, field, new_values)
                            elif isinstance(old_value, ast.AST):
                                new_node = self.visit(old_value)
                                if new_node is None:
                                    delattr(node, field)
                                else:
                                    setattr(node, field, new_node)
                        return node

                transformer = DecoratorTransformer()
                transformed_stmts = []
                for stmt in pre_accumulator_stmts:
                    result = transformer.visit(stmt)
                    if isinstance(result, list):
                        transformed_stmts.extend(result)
                    elif result is not None:
                        transformed_stmts.append(result)
                
                pre_acc_module = ast.Module(body=transformed_stmts, type_ignores=[])
                ast.fix_missing_locations(pre_acc_module)
                self.expander._macro_helpers.sanitize_locations(pre_acc_module)
                
                compiled_pre_acc = compile(pre_acc_module, f'<macro_{macro_name}_pre_acc>', 'exec')
                exec(compiled_pre_acc, exec_globals)
            except Exception as e:
                raise RuntimeError(f"Error executing pre-accumulator logic for '{macro_name}': {e}") from e

    def execute_accumulator_block(self, accumulator_block_body: List[ast.AST], exec_globals: Dict[str, Any], macro_name: str):
        """
        Executes the body of the AST_ACCUMULATOR_BLOCK.
        """
        try:
            if accumulator_block_body:
                accumulator_block_ast = ast.Module(body=accumulator_block_body, type_ignores=[])
                ast.fix_missing_locations(accumulator_block_ast)
                compiled_block = compile(accumulator_block_ast, f'<macro_{macro_name}_accumulator>', 'exec')
                exec(compiled_block, exec_globals)
        except Exception as e:
            raise RuntimeError(f"Error executing macro accumulator block for '{macro_name}': {e}")

    def execute_macro_logic_ast(self, registered_macro_name: str, macro_func: Callable, user_args: Dict[str, Any]) -> List[ast.AST]:
        """
        Executes the macro's Python logic within AST_ACCUMULATOR_BLOCK and collects
        AST nodes from QUASI_QUOTE_BLOCK calls. This is Phase 1 of the PPTMS.
        """
        import textwrap
        import inspect
        from .quoting import AST_ACCUMULATOR_BLOCK
        
        if getattr(macro_func, '_is_structure_template_wrapper', False):
            expanded_nodes = macro_func(**user_args)
            if isinstance(expanded_nodes, list) and all(isinstance(x, ast.AST) for x in expanded_nodes):
                return expanded_nodes
            else:
                raise ValueError(f"Structure template wrapper '{registered_macro_name}' did not return a list of AST nodes, got {type(expanded_nodes)}")

        macro_info = self.expander.macro_registry.get_template(registered_macro_name)
        if macro_info.get('is_class_template'):
            if not hasattr(macro_func, '__self__') or not hasattr(macro_func.__self__, '__class__'):
                raise ValueError(f"Class macro function {macro_func.__name__} is not bound to an instance.")
            
            class_obj = macro_func.__self__.__class__
            source_code = inspect.getsource(class_obj.__call__)
            dedented_source_code = textwrap.dedent(source_code)
            func_ast = ast.parse(dedented_source_code)
            
            if not func_ast.body or not isinstance(func_ast.body[0], (ast.FunctionDef, ast.AsyncFunctionDef)):
                raise ValueError(f"Class macro __call__ method for '{registered_macro_name}' must be a function definition.")
            macro_func_def = func_ast.body[0]
            user_args['self'] = macro_func.__self__
        else:
            macro_func_def = macro_info['func_ast']
        
        if not macro_func_def:
            raise ValueError(f"Could not find function definition for macro '{macro_func.__name__}' in its AST.")
        
        self.expander.current_macro_accumulator = []
        
        # Reset the generated line counter for this macro expansion
        self.expander._qqb_generated_line_counter = 1
        
        macro_def_lineno = macro_info.get('absolute_def_lineno', 0)
        
        macro_func_def = copy.deepcopy(macro_func_def)
        if macro_def_lineno > 1:
            ast.increment_lineno(macro_func_def, macro_def_lineno - 1)
            
        injector = self.expander._macro_helpers.QuasiQuoteBlockLineInjector()
        macro_func_def = injector.visit(macro_func_def)
        
        exec_globals = self.prepare_execution_environment(macro_func, user_args, macro_def_lineno)
        
        # Add macro context for source mapping
        exec_globals['__current_macro_name__'] = registered_macro_name.split('.')[-1]  # Use short name
        exec_globals['__current_macro_def_file__'] = macro_info.get('absolute_def_filename', self.expander.filepath)


        temp_macro_module_ast = ast.Module(body=[macro_func_def], type_ignores=[])
        ast.fix_missing_locations(temp_macro_module_ast)
        
        temp_macro_module_ast = self.expander.extension_macro_transformer.transform_macro_ast(temp_macro_module_ast)
        temp_macro_module_ast = self.expander.generic_extension_transformer.transform_ast(temp_macro_module_ast)
        ast.fix_missing_locations(temp_macro_module_ast)
        
        macro_info = self.expander.macro_registry.get_template(registered_macro_name)
        macro_info['_current_registry'] = self.expander.macro_registry
        
        temp_macro_module_ast = self.expander.meta_macro_transformer.transform_macro_ast(
            temp_macro_module_ast,
            macro_metadata=macro_info
        )
        
        transformed_macro_module_ast = self.expander.visit(temp_macro_module_ast)
        
        if not transformed_macro_module_ast.body or not isinstance(transformed_macro_module_ast.body[0], (ast.FunctionDef, ast.AsyncFunctionDef)):
            raise RuntimeError(f"Macro '{macro_func.__name__}' transformation resulted in an invalid AST.")
        transformed_macro_func_def = transformed_macro_module_ast.body[0]
        
        accumulator_block_body = self.find_accumulator_block_body(transformed_macro_func_def, macro_func.__name__)
        
        self.process_pre_accumulator_assignments(transformed_macro_func_def, exec_globals, macro_func.__name__)
        self.execute_accumulator_block(accumulator_block_body, exec_globals, macro_func.__name__)
        
        accumulated_nodes = list(self.expander.current_macro_accumulator)
        
        return accumulated_nodes