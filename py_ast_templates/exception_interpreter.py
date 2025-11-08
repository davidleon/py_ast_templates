import sys
import traceback
from typing import List, Tuple, Dict, Any, Union
from py_ast_templates.debug import MacroDebugInfo
from py_ast_templates.source_map import SourceMapEntry

# Define a type alias for the simplified source map entry
# Note: This is only for backward compatibility - the real SourceMapEntry is in source_map.py
# SourceMapEntry = Tuple[int, str, int, str] # (generated_start_lineno, original_filepath, original_lineno, macro_name)

def install_exception_hook(source_map_data: Union[List, MacroDebugInfo, Dict], expanded_code_str: str):
    """
    Installs a custom exception hook that interprets tracebacks from macro-generated code
    using the provided source map data.
    """
    original_excepthook = sys.excepthook
    expanded_code_lines = expanded_code_str.splitlines()

    def custom_excepthook(exc_type, exc_value, tb):
        # Get the formatted traceback
        formatted_tb = traceback.format_exception(exc_type, exc_value, tb)

        # Iterate through the traceback frames to find macro-generated code
        new_formatted_tb = []
        for line in formatted_tb:
            if "<macro_generated_code>" in line:
                # Extract line number from the traceback line
                try:
                    # Example: '  File "<macro_generated_code>", line 5, in <module>'
                    parts = line.split(", line ")
                    lineno_str = parts[1].split(", in ")[0]
                    generated_lineno = int(lineno_str)
                except (IndexError, ValueError):
                    new_formatted_tb.append(line)
                    continue

                # Find the closest source map entry
                best_match = None
                min_diff = float('inf')

                # Handle different input formats (MacroDebugInfo, deserialized JSON dict, list of tuples, etc.)
                entries = []
                
                if isinstance(source_map_data, dict) and 'macro_expansions' in source_map_data:
                    # Handle deserialized JSON format from to_json_serializable
                    # Convert back to legacy format for compatibility
                    for expansion in source_map_data.get('macro_expansions', []):
                        original_location = expansion.get('original_location', {})
                        if original_location:
                            # Use the original file location for the mapping
                            macro_name = expansion.get('macro_name', '<unknown>')
                            # Extract just the class name without the module path
                            macro_name = macro_name.split('.')[-1] if '.' in macro_name else macro_name
                            entries.append((
                                1,  # generated_start_lineno (placeholder)
                                original_location.get('filename', '<unknown>'),
                                original_location.get('lineno', 1),
                                macro_name
                            ))
                elif isinstance(source_map_data, MacroDebugInfo):
                    # Convert MacroDebugInfo to the expected format
                    entries = source_map_data.to_legacy_format()
                else:
                    # It could be list of tuples or list of SourceMapEntry objects
                    for entry in source_map_data:
                        if isinstance(entry, tuple):  # Already a tuple
                            entries.append(entry)
                        elif hasattr(entry, 'generated_line'):  # SourceMapEntry object
                            # Convert SourceMapEntry object to tuple format
                            entries.append((
                                entry.generated_line,
                                entry.template_name,
                                entry.template_line,
                                entry.template_name.split('.')[-1] if '.' in entry.template_name else entry.template_name
                            ))
                        else:  # Some other format
                            entries.append(entry)

                for entry in entries:
                    if isinstance(entry, tuple):
                        gen_start_lineno, original_filepath, original_lineno, macro_name = entry
                    elif hasattr(entry, 'generated_line'):  # SourceMapEntry object
                        gen_start_lineno = entry.generated_line
                        original_filepath = entry.template_name
                        original_lineno = entry.template_line
                        macro_name = entry.template_name.split('.')[-1] if '.' in entry.template_name else entry.template_name
                    else:
                        continue  # Skip unknown format
                        
                    if generated_lineno >= gen_start_lineno:
                        diff = generated_lineno - gen_start_lineno
                        if diff < min_diff:
                            min_diff = diff
                            best_match = entry

                if best_match:
                    if isinstance(best_match, tuple):
                        _, original_filepath, original_lineno, macro_name = best_match
                    elif hasattr(best_match, 'generated_line'):  # SourceMapEntry object
                        original_filepath = best_match.template_name
                        original_lineno = best_match.template_line
                        macro_name = best_match.template_name.split('.')[-1] if '.' in best_match.template_name else best_match.template_name
                    else:
                        # Skip if not in expected format
                        new_formatted_tb.append(line)
                        continue
                        
                    new_formatted_tb.append(
                        f"  File \"{original_filepath}\", line {original_lineno}, in <macro_call> (expanded from macro '{macro_name}')\n"
                    )
                    if generated_lineno <= len(expanded_code_lines):
                        new_formatted_tb.append(f"    {expanded_code_lines[generated_lineno - 1].strip()}\n")
                else:
                    new_formatted_tb.append(line)
            else:
                new_formatted_tb.append(line)

        sys.stderr.write("".join(new_formatted_tb))

    sys.excepthook = custom_excepthook

def uninstall_exception_hook():
    """Uninstalls the custom exception hook, restoring the original."""
    sys.excepthook = sys.__excepthook__