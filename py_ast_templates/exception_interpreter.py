import sys
import traceback
from typing import List, Tuple, Dict, Any

# Define a type alias for the simplified source map entry
SourceMapEntry = Tuple[int, str, int, str] # (generated_start_lineno, original_filepath, original_lineno, macro_name)

def install_exception_hook(source_map_data: List[SourceMapEntry], expanded_code_str: str):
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
                best_match: SourceMapEntry = None
                min_diff = float('inf')

                for entry in source_map_data:
                    gen_start_lineno, original_filepath, original_lineno, macro_name = entry
                    if generated_lineno >= gen_start_lineno:
                        diff = generated_lineno - gen_start_lineno
                        if diff < min_diff:
                            min_diff = diff
                            best_match = entry

                if best_match:
                    _, original_filepath, original_lineno, macro_name = best_match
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