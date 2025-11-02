import os
import traceback
import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from py_ast_templates.transformer import TemplateASTTransformer

def print_template_error_hint(
    e: Exception,
    transformer: 'TemplateASTTransformer',
    template_file_path: str,
    context_lines: int = 2
):
    """
    Prints a user-friendly hint for errors originating from generated code,
    translating the error line back to the template source and displaying a snippet.
    It also handles cases where the error originates from a function called by the template,
    by identifying the macro's invocation point in the generated code.

    Args:
        e: The exception that was caught.
        transformer: The TemplateASTTransformer instance used for code generation.
        template_file_path: The absolute path to the template file.
        context_lines: Number of lines of context to show around the error line.
    """
    print(f"\n--- Error in Generated Code ---\nError Type: {type(e).__name__}\nError Message: {e}")
    print("\nFull Traceback:\n", traceback.format_exc())

    generated_error_line = None
    tb_list = traceback.extract_tb(e.__traceback__)
    
    for frame in reversed(tb_list):
        if frame.filename == '<macro_generated_code>':
            generated_error_line = frame.lineno
            break

    if generated_error_line:
        print(f"\nIdentified error in generated code at line: {generated_error_line}")

        source_map_entry = None
        for entry in transformer.source_map._entries:
            if entry.generated_line == generated_error_line:
                source_map_entry = entry
                break

        if source_map_entry:
            # The template_line in SourceMapEntry is already the absolute line number
            template_absolute_error_line_display = source_map_entry.template_line

            print(f"\n--- Source Map Hint ---")
            print(f"The error in generated code line {generated_error_line} corresponds to template '{source_map_entry.template_name}' line {template_absolute_error_line_display}.")

            _print_template_snippet(template_file_path, template_absolute_error_line_display, context_lines)

        else:
            print(f"\n--- Source Map Hint ---")
            print(f"Could not find a source map entry for generated line {generated_error_line}. This might indicate the error originated in an external function called by the generated code.")
    else:
        print("No frame from '<macro-generated>' found in traceback. The error likely originated outside the generated code.")

def _print_template_snippet(template_file_path: str, absolute_line_number: int, context_lines: int = 2):
    """
    (Internal) Reads the template file and prints a snippet around the given absolute line number,
    highlighting the problematic line.
    """
    try:
        with open(template_file_path, 'r') as f:
            lines = f.readlines()
        
        start_line = max(0, absolute_line_number - 1 - context_lines)
        end_line = min(len(lines), absolute_line_number - 1 + context_lines + 1)

        print(f"\n--- Template Snippet (from {os.path.basename(template_file_path)}) ---")
        for i in range(start_line, end_line):
            line_content = lines[i].rstrip()
            line_num = i + 1
            if line_num == absolute_line_number:
                print(f"> {line_num:4d} {line_content}")
            else:
                print(f"  {line_num:4d} {line_content}")
        print("------------------------------------")

    except FileNotFoundError:
        print(f"Error: Template file not found at {template_file_path}")
    except Exception as e:
        print(f"Error reading template file: {e}")