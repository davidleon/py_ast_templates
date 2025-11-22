import ast
from typing import List, Any, Dict, Tuple, Union, Callable
import inspect # Added for inspect.signature

# NOTE: Avoid importing MacroExpander directly to prevent circular imports
# Import helper functions that don't require MacroExpander to avoid circular import problems
from .quoting import _evaluate_ast_node
from .quasi_quote_utils import handle_quasi_quote_literal
from .debug import SourceLocation, MacroContext
from .debug import MacroExpansion, SourceReference

class MacroASTVisitors:
    """
    Contains AST visiting methods for MacroExpander.
    These methods are designed to be called from a MacroExpander instance,
    and thus expect 'self' to refer to the MacroExpander.
    """
    def __init__(self, expander_instance: 'MacroExpander'): # Updated type hint
        self.expander = expander_instance

    def visit(self, node):
        """Visit a node."""
        method = 'visit_' + node.__class__.__name__
        visitor = getattr(self, method, self.generic_visit)
        return visitor(node)

    def generic_visit(self, node):
        """Called if no explicit visitor function exists for a node."""
        for field, old_value in ast.iter_fields(node):
            if isinstance(old_value, list):
                new_values = []
                for value in old_value:
                    if isinstance(value, ast.AST):
                        value = self.visit(value)
                        if value is None:
                            continue
                        elif not isinstance(value, ast.AST):
                            new_values.extend(value)
                            continue
                    new_values.append(value)
                old_value[:] = new_values
            elif isinstance(old_value, ast.AST):
                new_node = self.visit(old_value)
                if new_node is None:
                    delattr(node, field)
                else:
                    setattr(node, field, new_node)
        return node

    def visit_Module(self, node: ast.Module) -> ast.Module:
        is_top_level = not self.expander._in_top_level_module
        if is_top_level:
            self.expander._in_top_level_module = True
        
        new_body = []
        for i, stmt in enumerate(node.body):
            transformed_stmt = self.expander.visit(stmt)

            if isinstance(transformed_stmt, list):
                new_body.extend(transformed_stmt)
            elif transformed_stmt is not None:
                new_body.append(transformed_stmt)
                if is_top_level and not (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call) and
                        isinstance(stmt.value.func, ast.Name) and \
                        self.expander._macro_helpers.resolve_macro_name(stmt.value.func.id) in self.expander.macro_registry.templates): # Updated call
                    self.expander.current_generated_lineno += 1

        if is_top_level:
            self.expander._in_top_level_module = False
        
        node.body = new_body
        return node

    def visit_Expr(self, node: ast.Expr) -> Union[ast.Expr, List[ast.AST]]:
        self.expander.generic_visit(node)

        if isinstance(node.value, ast.Call):
            call_node = node.value
            if isinstance(call_node.func, ast.Name):
                macro_name = call_node.func.id
                full_macro_name = self.expander._macro_helpers.resolve_macro_name(macro_name) # Updated call
            elif isinstance(call_node.func, ast.Attribute):
                macro_name = call_node.func.attr
                full_macro_name = self.expander._macro_helpers.resolve_macro_name(macro_name) # Updated call
                
                def _get_full_attribute_name(attr_node):
                    if isinstance(attr_node, ast.Name):
                        return attr_node.id
                    elif isinstance(attr_node, ast.Attribute):
                        value_name = _get_full_attribute_name(attr_node.value)
                        if value_name is None:
                            return None
                        return value_name + '.' + attr_node.attr
                    else:
                        return None
                        
                full_qualified_name = _get_full_attribute_name(call_node.func)
                if full_qualified_name and full_qualified_name in self.expander.macro_registry.templates:
                    full_macro_name = full_qualified_name
            else:
                return node

            if full_macro_name in self.expander.macro_registry.templates:
                    macro_info = self.expander.macro_registry.get_template(full_macro_name)

                    if macro_info.get('is_class_template'):
                        macro_cls = macro_info['cls']
                        args, kwargs = self.expander._macro_helpers.extract_call_arguments(call_node) # Updated call

                        try:
                            evaluated_args = [_evaluate_ast_node(arg, self.expander.global_context) for arg in args]
                            evaluated_kwargs = {k: _evaluate_ast_node(v, self.expander.global_context) for k, v in kwargs.items()}
                            macro_instance = macro_cls(*evaluated_args, **evaluated_kwargs)
                        except Exception as e:
                            raise RuntimeError(f"Error instantiating class macro \"{full_macro_name}\": {e}")

                        if not hasattr(macro_instance, '__call__') or not callable(macro_instance.__call__):
                            raise TypeError(f"Class macro \"{full_macro_name}\" must have a __call__ method.")

                        original_location = SourceLocation(filename=self.expander.filepath, lineno=node.lineno, col_offset=node.col_offset)
                        macro_expansion = MacroExpansion(
                            macro_name=full_macro_name,
                            original_location=original_location,
                            template_args={}
                        )
                        self.expander.debug_info.macro_expansions.append(macro_expansion)

                        user_args_with_call_node = {'call_node': node}

                        expanded_nodes = self.expander._macro_execution_logic.execute_macro_logic_ast(full_macro_name, macro_instance.__call__, user_args_with_call_node) # Updated call

                        macro_expansion.expanded_nodes = expanded_nodes

                        for n in expanded_nodes:
                            macro_context = None
                            if hasattr(self.expander, '_current_macro_exec_globals') and '__macro_context__' in self.expander._current_macro_exec_globals:
                                macro_context = self.expander._current_macro_exec_globals['__macro_context__']
                                if hasattr(macro_context, '_preserve_lines') and macro_context._preserve_lines:
                                    ast.fix_missing_locations(n)
                                elif hasattr(self.expander, 'direct_ast_debug') and self.expander.direct_ast_debug:
                                    macro_info = self.expander.macro_registry.get_template(full_macro_name)
                                    def_lineno = macro_info.get('absolute_def_lineno', n.lineno if hasattr(n, 'lineno') else 1)
                                    def_filename = macro_info.get('absolute_def_filename', self.expander.filepath)
                                    
                                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                                        first_stmt_line = n.lineno
                                        for stmt in n.body:
                                            if hasattr(stmt, 'lineno') and stmt.lineno > 0:
                                                first_stmt_line = stmt.lineno
                                                break
                                        
                                        quasi_literal_offset = n.lineno
                                        target_line = def_lineno + quasi_literal_offset - 1
                                        
                                        if target_line > 0 and hasattr(n, 'lineno'):
                                            original_main_lineno = n.lineno
                                            offset = target_line - original_main_lineno
                                            
                                            for node_to_adjust in ast.walk(n):
                                                if hasattr(node_to_adjust, 'lineno') and node_to_adjust.lineno > 0:
                                                    original_lineno = node_to_adjust.lineno
                                                    node_to_adjust.lineno = max(1, original_lineno + offset)
                                                    
                                                    if hasattr(node_to_adjust, 'end_lineno') and node_to_adjust.end_lineno is not None:
                                                        original_end_lineno = node_to_adjust.end_lineno
                                                        node_to_adjust.end_lineno = max(node_to_adjust.lineno, original_end_lineno + offset)
                                            
                                            ast.fix_missing_locations(n)
                                        else:
                                            ast.copy_location(n, node)
                                            ast.fix_missing_locations(n)
                                    else:
                                        if def_lineno > 0 and hasattr(n, 'lineno'):
                                            original_main_lineno = n.lineno
                                            offset = def_lineno - original_main_lineno
                                            
                                            for node_to_adjust in ast.walk(n):
                                                if hasattr(node_to_adjust, 'lineno') and node_to_adjust.lineno > 0:
                                                    original_lineno = node_to_adjust.lineno
                                                    node_to_adjust.lineno = max(1, original_lineno + offset)
                                                    
                                                    if hasattr(node_to_adjust, 'end_lineno') and node_to_adjust.end_lineno is not None:
                                                        original_end_lineno = node_to_adjust.end_lineno
                                                        node_to_adjust.end_lineno = max(node_to_adjust.lineno, original_end_lineno + offset)
                                            
                                            ast.fix_missing_locations(n)
                                        else:
                                            ast.copy_location(n, node)
                                            ast.fix_missing_locations(n)
                                elif hasattr(macro_context, '_offset_lines') and macro_context._offset_lines is not None:
                                    original_lineno = n.lineno if hasattr(n, 'lineno') else node.lineno
                                    n.lineno = macro_context.map_line(original_lineno)
                                    ast.fix_missing_locations(n)
                                elif hasattr(self.expander, 'debug_mode') and self.expander.debug_mode and hasattr(self.expander, '_debug_info'):
                                    header_offset = self.expander._debug_info.get('header_lines', 0)
                                    if hasattr(n, 'lineno'):
                                        n.lineno = n.lineno + header_offset
                                    for child_node in ast.walk(n):
                                        if hasattr(child_node, 'lineno') and child_node != n:
                                            child_node.lineno = child_node.lineno + header_offset
                                    ast.fix_missing_locations(n)
                                else:
                                    ast.copy_location(n, node)
                                    ast.fix_missing_locations(n)
                            else:
                                ast.copy_location(n, node)
                                ast.fix_missing_locations(n)
                            
                            if hasattr(n, 'lineno') and hasattr(n, 'col_offset'):
                                end_lineno = n.end_lineno if hasattr(n, 'end_lineno') else n.lineno
                                end_col_offset = n.end_col_offset if hasattr(n, 'end_col_offset') else n.col_offset + 1
                                
                                original_text = ""
                                if self.expander.source_code:
                                    source_lines = self.expander.source_code.splitlines()
                                    if 1 <= n.lineno <= len(source_lines):
                                        line = source_lines[n.lineno - 1]
                                        original_text = line
                                
                                setattr(n, '_source_ref', SourceReference(
                                    filename=self.expander.filepath,
                                    lineno=n.lineno,
                                    col_offset=n.col_offset,
                                    end_lineno=end_lineno,
                                    end_col_offset=end_col_offset,
                                    original_text=original_text,
                                    macro_name=full_macro_name
                                ))

                        if expanded_nodes:
                            self.expander._record_source_map_for_expansion(expanded_nodes, full_macro_name, node.lineno)

                        return expanded_nodes
                    else:
                        macro_func = macro_info['func']
                        
                        call_args, call_kwargs = self.expander._macro_helpers.extract_call_arguments(call_node) # Updated call

                        macro_func_args_for_exec = {}
                        macro_signature = inspect.signature(macro_func)
                        param_names = list(macro_signature.parameters.keys())

                        exec_globals_for_args = self.expander._macro_execution_logic.prepare_execution_environment(macro_func, {}, 0) # Updated call
                        
                        for i, param_name in enumerate(param_names):
                            if i < len(call_args):
                                try:
                                    evaluated_arg = _evaluate_ast_node(call_args[i], exec_globals_for_args)
                                    macro_func_args_for_exec[param_name] = evaluated_arg
                                except Exception as e:
                                    macro_func_args_for_exec[param_name] = call_args[i]
                            elif param_name in call_kwargs:
                                try:
                                    evaluated_kwarg = _evaluate_ast_node(call_kwargs[param_name], exec_globals_for_args)
                                    macro_func_args_for_exec[param_name] = evaluated_kwarg
                                except Exception as e:
                                    macro_func_args_for_exec[param_name] = call_kwargs[param_name]

                        macro_func_args_for_exec['__decorated_function__'] = node
                        macro_func_args_for_exec['call_node'] = call_node
                        
                        original_location = SourceLocation(filename=self.expander.filepath, lineno=call_node.lineno, col_offset=call_node.col_offset)
                        macro_expansion = MacroExpansion(
                            macro_name=full_macro_name,
                            original_location=original_location,
                            template_args=macro_func_args_for_exec
                        )
                        self.expander.debug_info.macro_expansions.append(macro_expansion)

                        expanded_nodes = self.expander._macro_execution_logic.execute_macro_logic_ast(full_macro_name, macro_func, macro_func_args_for_exec)

                        macro_expansion.expanded_nodes = expanded_nodes

                        for n in expanded_nodes:
                            macro_context = None
                            if hasattr(self.expander, '_current_macro_exec_globals') and '__macro_context__' in self.expander._current_macro_exec_globals:
                                macro_context = self.expander._current_macro_exec_globals['__macro_context__']
                                
                                decorator_lineno = call_node.lineno if hasattr(call_node, 'lineno') else node.lineno  # Fixed: using node instead of undefined func_node
                                
                                original_text = ""
                                if self.expander.source_code:
                                    source_lines = self.expander.source_code.splitlines()
                                    if 1 <= decorator_lineno <= len(source_lines):
                                        line = source_lines[decorator_lineno - 1]
                                        original_text = line
                                
                                if macro_context:
                                    source_ref = macro_context.create_source_reference(n, full_macro_name)
                                    setattr(n, '_source_ref', source_ref)
                                else:
                                    setattr(n, '_source_ref', SourceReference(
                                        filename=self.expander.filepath,
                                        lineno=decorator_lineno,
                                        col_offset=call_node.col_offset if hasattr(call_node, 'col_offset') else 0,
                                        end_lineno=n.end_lineno if hasattr(n, 'end_lineno') else n.lineno,
                                        end_col_offset=n.end_col_offset if hasattr(n, 'end_col_offset') else n.col_offset + 1,
                                        original_text=original_text,
                                        macro_name=full_macro_name  # Fixed: using full_macro_name instead of macro_name
                                    ))

                        if expanded_nodes:
                            template_line = node.lineno  # Fixed: using node instead of undefined func_node
                            if expanded_nodes and hasattr(expanded_nodes[0], '_template_source_line'):
                                template_line = expanded_nodes[0]._template_source_line
                            
                            start_line = self.expander.current_generated_lineno
                            self.expander.macro_call_locations.append((
                                start_line,
                                self.expander.filepath,
                                template_line,
                                full_macro_name.split('.')[-1]  # Fixed: using full_macro_name instead of macro_name
                            ))
                            self.expander.current_generated_lineno += len(expanded_nodes)

                        return expanded_nodes

        return self.expander.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> Union[ast.FunctionDef, List[ast.AST]]:
        # Process decorators that might be macro calls
        current_node = node
        processed_any = True
        
        # Keep processing until no more macro decorators are found
        while processed_any:
            processed_any = False
            # Check if current_node is a list (result of transformation) and handle appropriately
            if isinstance(current_node, list):
                # If it's a list, we can't process decorators on it, so return it directly
                return current_node
            
            # Process decorators in reverse order (as they are applied)
            for i, decorator in enumerate(reversed(current_node.decorator_list)):
                # Check if this decorator is a macro call
                if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Name):
                    macro_name = decorator.func.id
                    full_macro_name = self.expander._macro_helpers.resolve_macro_name(macro_name)  # Updated call
                    
                    # Check if this is a registered macro template
                    if full_macro_name in self.expander.macro_registry.templates:
                        # This is a macro decorator - expand it with the function as context
                        # Remove this decorator from the function before passing it to the macro
                        modified_func = ast.FunctionDef(
                            name=current_node.name,
                            args=current_node.args,
                            body=current_node.body,
                            decorator_list=[d for j, d in enumerate(current_node.decorator_list) if j != len(current_node.decorator_list) - 1 - i],
                            returns=current_node.returns,
                            lineno=current_node.lineno,
                            col_offset=current_node.col_offset
                        )
                        ast.copy_location(modified_func, current_node)
                        ast.fix_missing_locations(modified_func)
                        result = self._expand_decorator_macro(self.expander, modified_func, decorator, full_macro_name)  # Updated call
                        current_node = result
                        processed_any = True
                        break  # Break to reprocess the new node/decorators
                elif isinstance(decorator, ast.Name):
                    # Check for simple macro decorator (without arguments)
                    macro_name = decorator.id
                    full_macro_name = self.expander._macro_helpers.resolve_macro_name(macro_name)  # Updated call
                    
                    if full_macro_name in self.expander.macro_registry.templates:
                        # This is a simple macro decorator - expand it with the function as context
                        # Create a dummy Call node for consistency
                        dummy_call = ast.Call(func=decorator, args=[], keywords=[])
                        # Copy location info from the decorator to the dummy call
                        ast.copy_location(dummy_call, decorator)
                        # Remove this decorator from the function before passing it to the macro
                        modified_func = ast.FunctionDef(
                            name=current_node.name,
                            args=current_node.args,
                            body=current_node.body,
                            decorator_list=[d for j, d in enumerate(current_node.decorator_list) if j != len(current_node.decorator_list) - 1 - i],
                            returns=current_node.returns,
                            lineno=current_node.lineno,
                            col_offset=current_node.col_offset
                        )
                        ast.copy_location(modified_func, current_node)
                        ast.fix_missing_locations(modified_func)
                        result = self._expand_decorator_macro(self.expander, modified_func, dummy_call, full_macro_name)  # Updated call
                        current_node = result
                        processed_any = True
                        break  # Break to reprocess the new node/decorators
        
        # Visit the function body to process nested nodes, but only if current_node is not a list
        if not isinstance(current_node, list):
            # Since we're in this method, we should call generic_visit on the current node
            # but to avoid infinite recursion, we need to make sure to only process the body
            current_node.body = [self.expander.visit(stmt) for stmt in current_node.body]
        
        return current_node

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> Union[ast.AsyncFunctionDef, List[ast.AST]]:
        # Process decorators that might be macro calls - same logic as visit_FunctionDef
        current_node = node
        processed_any = True
        
        # Keep processing until no more macro decorators are found
        while processed_any:
            processed_any = False
            # Check if current_node is a list (result of transformation) and handle appropriately
            if isinstance(current_node, list):
                # If it's a list, we can't process decorators on it, so return it directly
                return current_node
            
            # Process decorators in reverse order (as they are applied)
            for i, decorator in enumerate(reversed(current_node.decorator_list)):
                # Check if this decorator is a macro call
                if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Name):
                    macro_name = decorator.func.id
                    full_macro_name = self.expander._macro_helpers.resolve_macro_name(macro_name)  # Updated call
                    
                    # Check if this is a registered macro template
                    if full_macro_name in self.expander.macro_registry.templates:
                        # This is a macro decorator - expand it with the function as context
                        # Remove this decorator from the function before passing it to the macro
                        modified_func = ast.AsyncFunctionDef(
                            name=current_node.name,
                            args=current_node.args,
                            body=current_node.body,
                            decorator_list=[d for j, d in enumerate(current_node.decorator_list) if j != len(current_node.decorator_list) - 1 - i],
                            returns=current_node.returns,
                            lineno=current_node.lineno,
                            col_offset=current_node.col_offset
                        )
                        ast.copy_location(modified_func, current_node)
                        ast.fix_missing_locations(modified_func)
                        result = self._expand_decorator_macro(self.expander, modified_func, decorator, full_macro_name)  # Updated call
                        current_node = result
                        processed_any = True
                        break  # Break to reprocess the new node/decorators
                elif isinstance(decorator, ast.Name):
                    # Check for simple macro decorator (without arguments)
                    macro_name = decorator.id
                    full_macro_name = self.expander._macro_helpers.resolve_macro_name(macro_name)  # Updated call
                    
                    if full_macro_name in self.expander.macro_registry.templates:
                        # This is a simple macro decorator - expand it with the function as context
                        # Create a dummy Call node for consistency
                        dummy_call = ast.Call(func=decorator, args=[], keywords=[])
                        # Copy location info from the decorator to the dummy call
                        ast.copy_location(dummy_call, decorator)
                        # Remove this decorator from the function before passing it to the macro
                        modified_func = ast.AsyncFunctionDef(
                            name=current_node.name,
                            args=current_node.args,
                            body=current_node.body,
                            decorator_list=[d for j, d in enumerate(current_node.decorator_list) if j != len(current_node.decorator_list) - 1 - i],
                            returns=current_node.returns,
                            lineno=current_node.lineno,
                            col_offset=current_node.col_offset
                        )
                        ast.copy_location(modified_func, current_node)
                        ast.fix_missing_locations(modified_func)
                        result = self._expand_decorator_macro(self.expander, modified_func, dummy_call, full_macro_name)  # Updated call
                        current_node = result
                        processed_any = True
                        break  # Break to reprocess the new node/decorators
        
        # Visit the function body to process nested nodes, but only if current_node is not a list
        if not isinstance(current_node, list):
            # Since we're in this method, we should call generic_visit on the current node
            # but to avoid infinite recursion, we need to make sure to only process the body
            current_node.body = [self.expander.visit(stmt) for stmt in current_node.body]
        
        return current_node
        
        if not isinstance(current_node, list):
            self.expander.generic_visit(current_node)
        
        return current_node

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> Union[ast.AsyncFunctionDef, List[ast.AST]]:
        current_node = node
        processed_any = True
        
        while processed_any:
            processed_any = False
            if isinstance(current_node, list):
                return current_node
            
            for i, decorator in enumerate(reversed(current_node.decorator_list)):
                if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Name):
                    macro_name = decorator.func.id
                    full_macro_name = self.expander._macro_helpers_functions['resolve_macro_name'](self.expander, macro_name) # Updated call
                    
                    if full_macro_name in self.expander.macro_registry.templates:
                        modified_func = ast.AsyncFunctionDef(
                            name=current_node.name,
                            args=current_node.args,
                            body=current_node.body,
                            decorator_list=[d for j, d in enumerate(current_node.decorator_list) if j != len(current_node.decorator_list) - 1 - i],
                            returns=current_node.returns,
                            lineno=current_node.lineno,
                            col_offset=current_node.col_offset
                        )
                        ast.copy_location(modified_func, current_node)
                        ast.fix_missing_locations(modified_func)
                        result = self._expand_decorator_macro(self.expander, modified_func, decorator, full_macro_name) # Updated call
                        current_node = result
                        processed_any = True
                        break
                elif isinstance(decorator, ast.Name):
                    macro_name = decorator.id
                    full_macro_name = self.expander._macro_helpers._resolve_macro_name(self.expander, macro_name) # Updated call
                    
                    if full_macro_name in self.expander.macro_registry.templates:
                        dummy_call = ast.Call(func=decorator, args=[], keywords=[])
                        ast.copy_location(dummy_call, decorator)
                        modified_func = ast.AsyncFunctionDef(
                            name=current_node.name,
                            args=current_node.args,
                            body=current_node.body,
                            decorator_list=[d for j, d in enumerate(current_node.decorator_list) if j != len(current_node.decorator_list) - 1 - i],
                            returns=current_node.returns,
                            lineno=current_node.lineno,
                            col_offset=current_node.col_offset
                        )
                        ast.copy_location(modified_func, current_node)
                        ast.fix_missing_locations(modified_func)
                        result = self._expand_decorator_macro(self.expander, modified_func, dummy_call, full_macro_name) # Updated call
                        current_node = result
                        processed_any = True
                        break
        
        if not isinstance(current_node, list):
            self.expander.generic_visit(current_node)
        
        return current_node

    def _expand_decorator_macro(self, expander_instance: 'MacroExpander', func_node: ast.FunctionDef, decorator_call: ast.Call, macro_name: str) -> Union[ast.FunctionDef, List[ast.AST]]: # Added expander_instance
        macro_info = expander_instance.macro_registry.get_template(macro_name) # Updated call
        
        if macro_info.get('is_class_template'):
            macro_cls = macro_info['cls']
            args, kwargs = self.expander._macro_helpers.extract_call_arguments(decorator_call) # Updated call
            
            try:
                evaluated_args = [_evaluate_ast_node(arg, expander_instance.global_context) for arg in args] # Updated call
                evaluated_kwargs = {k: _evaluate_ast_node(v, expander_instance.global_context) for k, v in kwargs.items()} # Updated call
                macro_instance = macro_cls(*evaluated_args, **evaluated_kwargs)
            except Exception as e:
                raise RuntimeError(f"Error instantiating class macro ' \"{macro_name}\"': {e}")

            if not hasattr(macro_instance, '__call__') or not callable(macro_instance.__call__):
                raise TypeError(f"Class macro ' \"{macro_name}\' must have a __call__ method.")

            user_args = {'__decorated_function__': func_node, 'call_node': decorator_call}
            
            original_location = SourceLocation(filename=expander_instance.filepath, lineno=decorator_call.lineno, col_offset=decorator_call.col_offset) # Updated call
            macro_expansion = MacroExpansion(
                macro_name=macro_name,
                original_location=original_location,
                template_args=user_args
            )
            expander_instance.debug_info.macro_expansions.append(macro_expansion) # Updated call

            expanded_nodes = expander_instance._macro_execution_logic.execute_macro_logic_ast(macro_name, macro_instance.__call__, user_args) # Updated call

            macro_expansion.expanded_nodes = expanded_nodes

            for n in expanded_nodes:
                macro_context = None
                if hasattr(expander_instance, '_current_macro_exec_globals') and '__macro_context__' in expander_instance._current_macro_exec_globals: # Updated call
                    macro_context = expander_instance._current_macro_exec_globals['__macro_context__'] # Updated call
                
                decorator_lineno = decorator_call.lineno if hasattr(decorator_call, 'lineno') else func_node.lineno
                
                original_text = ""
                if expander_instance.source_code: # Updated call
                    source_lines = expander_instance.source_code.splitlines() # Updated call
                    if 1 <= decorator_lineno <= len(source_lines):
                        line = source_lines[decorator_lineno - 1]
                        original_text = line
                
                if macro_context:
                    source_ref = macro_context.create_source_reference(n, macro_name)
                    setattr(n, '_source_ref', source_ref)
                else:
                    setattr(n, '_source_ref', SourceReference(
                        filename=expander_instance.filepath, # Updated call
                        lineno=decorator_lineno,
                        col_offset=decorator_call.col_offset if hasattr(decorator_call, 'col_offset') else 0,
                        end_lineno=n.end_lineno if hasattr(n, 'end_lineno') else n.lineno,
                        end_col_offset=n.end_col_offset if hasattr(n, 'end_col_offset') else n.col_offset + 1,
                        original_text=original_text,
                        macro_name=macro_name
                    ))

            if expanded_nodes:
                template_line = func_node.lineno
                if expanded_nodes and hasattr(expanded_nodes[0], '_template_source_line'):
                    template_line = expanded_nodes[0]._template_source_line
                
                start_line = expander_instance.current_generated_lineno # Updated call
                expander_instance.macro_call_locations.append(( # Updated call
                    start_line,
                    expander_instance.filepath, # Updated call
                    template_line,
                    macro_name.split('.')[-1]
                ))
                expander_instance.current_generated_lineno += len(expanded_nodes) # Updated call

            return expanded_nodes
        else:
            macro_func = macro_info['func']
            
            args, kwargs = self.expander._macro_helpers.extract_call_arguments(decorator_call) # Updated call

            macro_func_args_for_exec = {}
            macro_signature = inspect.signature(macro_func)
            param_names = list(macro_signature.parameters.keys())

            exec_globals_for_args = expander_instance._macro_execution_logic.prepare_execution_environment(macro_func, {}, 0) # Updated call
            
            for i, param_name in enumerate(param_names):
                if i < len(args):
                    try:
                        evaluated_arg = _evaluate_ast_node(args[i], exec_globals_for_args)
                        macro_func_args_for_exec[param_name] = evaluated_arg
                    except Exception as e:
                        macro_func_args_for_exec[param_name] = args[i]
                elif param_name in kwargs:
                    try:
                        evaluated_kwarg = _evaluate_ast_node(kwargs[param_name], exec_globals_for_args)
                        macro_func_args_for_exec[param_name] = evaluated_kwarg
                    except Exception as e:
                        macro_func_args_for_exec[param_name] = kwargs[param_name]

            macro_func_args_for_exec['__decorated_function__'] = func_node
            macro_func_args_for_exec['call_node'] = decorator_call
            
            original_location = SourceLocation(filename=expander_instance.filepath, lineno=decorator_call.lineno, col_offset=decorator_call.col_offset) # Updated call
            macro_expansion = MacroExpansion(
                macro_name=macro_name,
                original_location=original_location,
                template_args=macro_func_args_for_exec
            )
            expander_instance.debug_info.macro_expansions.append(macro_expansion) # Updated call

            expanded_nodes = expander_instance._macro_execution_logic.execute_macro_logic_ast(macro_name, macro_func, macro_func_args_for_exec) # Updated call

            macro_expansion.expanded_nodes = expanded_nodes

            for n in expanded_nodes:
                macro_context = None
                if hasattr(expander_instance, '_current_macro_exec_globals') and '__macro_context__' in expander_instance._current_macro_exec_globals: # Updated call
                    macro_context = expander_instance._current_macro_exec_globals['__macro_context__'] # Updated call
                
                decorator_lineno = decorator_call.lineno if hasattr(decorator_call, 'lineno') else func_node.lineno
                
                original_text = ""
                if expander_instance.source_code: # Updated call
                    source_lines = expander_instance.source_code.splitlines() # Updated call
                    if 1 <= decorator_lineno <= len(source_lines):
                        line = source_lines[decorator_lineno - 1]
                        original_text = line
                
                if macro_context:
                    source_ref = macro_context.create_source_reference(n, macro_name)
                    setattr(n, '_source_ref', source_ref)
                else:
                    setattr(n, '_source_ref', SourceReference(
                        filename=expander_instance.filepath, # Updated call
                        lineno=decorator_lineno,
                        col_offset=decorator_call.col_offset if hasattr(decorator_call, 'col_offset') else 0,
                        end_lineno=n.end_lineno if hasattr(n, 'end_lineno') else n.lineno,
                        end_col_offset=n.end_col_offset if hasattr(n, 'end_col_offset') else n.col_offset + 1,
                        original_text=original_text,
                        macro_name=macro_name
                    ))

            if expanded_nodes:
                template_line = func_node.lineno
                if expanded_nodes and hasattr(expanded_nodes[0], '_template_source_line'):
                    template_line = expanded_nodes[0]._template_source_line
                
                start_line = expander_instance.current_generated_lineno # Updated call
                expander_instance.macro_call_locations.append(( # Updated call
                    start_line,
                    expander_instance.filepath, # Updated call
                    template_line,
                    macro_name.split('.')[-1]
                ))
                expander_instance.current_generated_lineno += len(expanded_nodes) # Updated call

            return expanded_nodes

    def visit_With(self, node: ast.With) -> Union[ast.With, List[ast.AST]]:
        self.expander.generic_visit(node)
        
        for item in node.items:
            if isinstance(item.context_expr, ast.Name) and item.context_expr.id == 'quasi_quote_literal':
                return self._handle_quasi_quote_literal(self.expander, node, item) # Updated call
            elif isinstance(item.context_expr, ast.Call) and isinstance(item.context_expr.func, ast.Name) and item.context_expr.func.id == 'quasi_quote_literal':
                return self._handle_quasi_quote_literal(self.expander, node, item) # Updated call
            elif isinstance(item.context_expr, ast.Name) and item.context_expr.id == 'CAPTURE_CODE':
                return self._handle_capture_code(self.expander, node, item) # Updated call
            elif isinstance(item.context_expr, ast.Call) and isinstance(item.context_expr.func, ast.Name) and item.context_expr.func.id == 'CAPTURE_CODE':
                return self._handle_capture_code(self.expander, node, item) # Updated call
        
        return node

    def _handle_quasi_quote_literal(self, expander_instance: 'MacroExpander', node: ast.With, item: ast.withitem) -> List[ast.AST]: # Added expander_instance
        assign_node = handle_quasi_quote_literal(node, item)
        return [assign_node]

    def _handle_capture_code(self, expander_instance: 'MacroExpander', node: ast.With, item: ast.withitem) -> List[ast.AST]: # Added expander_instance
        captured_body_nodes = node.body
        
        auto_capture = False
        if isinstance(item.context_expr, ast.Call):
            for keyword in item.context_expr.keywords:
                if keyword.arg == 'auto_capture' and isinstance(keyword.value, ast.Constant):
                    auto_capture = keyword.value.value
                    break
        
        if item.optional_vars:
            if isinstance(item.optional_vars, ast.Name):
                target_var_name = item.optional_vars.id
                
                assign_node = ast.Assign(
                    targets=[ast.Name(id=target_var_name, ctx=ast.Store())],
                    value=ast.List(elts=captured_body_nodes, ctx=ast.Load())
                )
                ast.copy_location(assign_node, node)
                ast.fix_missing_locations(assign_node)
                
                return [assign_node]
            else:
                raise ValueError("CAPTURE_CODE 'as' target must be a simple variable name")
        else:
            if auto_capture:
                for captured_node in captured_body_nodes:
                    ast.fix_missing_locations(captured_node)
                return captured_body_nodes
            else:
                qqb_calls = []
                for stmt in captured_body_nodes:
                    qqb_call = ast.Call(
                        func=ast.Name(id='QUASI_QUOTE_BLOCK', ctx=ast.Load()),
                        args=[stmt],
                        keywords=[]
                    )
                    qqb_expr = ast.Expr(value=qqb_call)
                    ast.copy_location(qqb_expr, stmt)
                    ast.fix_missing_locations(qqb_expr)
                    qqb_calls.append(qqb_expr)
                
                for node in qqb_calls:
                    ast.fix_missing_locations(node)
                
                return qqb_calls