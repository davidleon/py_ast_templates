"""
Enhanced debugging extension that compiles functions with proper source file references.
"""

import ast
import tempfile
import hashlib
import linecache
import os
from typing import Dict, Any
from datetime import datetime

class MacroSourceDebugger:
    """
    Enhanced debugging extension that saves generated source code to files for better debugging.
    """
    
    def __init__(self, base_dir=None):
        self.base_dir = base_dir or os.getcwd()
        self.source_files = {}
        self._initialized = False
        self.debug_mode = True
        self._expansion_counter = 0
    
    def _initialize(self):
        """Initialize the directory for source files."""
        if not self._initialized:
            # Create a dedicated directory for macro expanded sources
            self.expanded_source_dir = os.path.join(self.base_dir, "macro_expanded_source")
            os.makedirs(self.expanded_source_dir, exist_ok=True)
            self._initialized = True
    
    def _get_unique_filename(self, function_name: str, source_code: str, expansion_id: str = None) -> str:
        """
        Generate a unique filename for the debug source file.
        
        Args:
            function_name: Name of the generated function
            source_code: The generated source code (for hash)
            expansion_id: Optional unique identifier for this expansion
            
        Returns:
            Unique filename
        """
        # Create a hash of the source code to ensure uniqueness
        source_hash = hashlib.md5(source_code.encode()).hexdigest()[:8]
        
        if expansion_id is None:
            self._expansion_counter += 1
            expansion_id = f"exp{self._expansion_counter:04d}"
        
        # Include timestamp and counter for additional uniqueness
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{expansion_id}_{function_name}_{timestamp}_{source_hash}.py"
        return filename
    
    def create_debug_source(self, function_name: str, source_code: str, original_file: str, original_line: int = 1, expansion_id: str = None) -> str:
        """
        Create a debug source file with proper line mapping.
        
        Args:
            function_name: Name of the generated function
            source_code: The generated source code
            original_file: Path to the original source file
            original_line: Line number in the original file where macro is defined
            expansion_id: Optional unique identifier for this expansion
            
        Returns:
            Path to the debug source file
        """
        self._initialize()
        
        # Create a unique filename
        filename = self._get_unique_filename(function_name, source_code, expansion_id)
        file_path = os.path.join(self.expanded_source_dir, filename)
        
        # Add comment header with mapping information
        debug_header = f'''# PyAST Templates Debug Source File
# Generated function: {function_name}
# Original file: {original_file}
# Original line: {original_line}
# Expansion ID: {expansion_id or "auto"}
# Generation time: {datetime.now().isoformat()}
# This file is for debugging purposes only

'''
        
        # Calculate the number of header lines to adjust line numbers
        header_lines = debug_header.count('\n')
        
        # Write the debug source
        with open(file_path, 'w') as f:
            f.write(debug_header)
            f.write(source_code)
        
        # Store in cache for linecache with proper line number adjustment
        source_lines = source_code.splitlines()
        header_lines_list = debug_header.splitlines()
        all_lines = header_lines_list + source_lines
        
        linecache.cache[file_path] = (
            len(all_lines),  # size
            None,  # mtime
            all_lines,  # lines
            file_path  # filename
        )
        
        # Store mapping for cleanup/reference
        self.source_files[file_path] = {
            'path': file_path,
            'original_file': original_file,
            'original_line': original_line,
            'function_name': function_name,
            'expansion_id': expansion_id or "auto",
            'header_lines': header_lines,
            'timestamp': datetime.now()
        }
        
        return file_path
    
    def get_line_offset(self, file_path: str) -> int:
        """
        Get the line offset for a debug source file.
        
        Args:
            file_path: Path to the debug source file
            
        Returns:
            Number of header lines to offset
        """
        if file_path in self.source_files:
            return self.source_files[file_path].get('header_lines', 0)
        return 0
    
    def adjust_source_for_debugging(self, source_code: str, file_path: str) -> str:
        """
        Adjust source code with proper line directives for debugging.
        
        Args:
            source_code: The source code to adjust
            file_path: Path to the debug source file
            
        Returns:
            Adjusted source code with line directives
        """
        if file_path not in self.source_files:
            return source_code
            
        header_lines = self.source_files[file_path].get('header_lines', 0)
        if header_lines <= 0:
            return source_code
            
        # Add line directive to map to the correct line number
        # This tells the Python interpreter that the following code should be treated as starting at line (header_lines + 1)
        adjusted_source = f"#line {header_lines + 1}\n{source_code}"
        return adjusted_source
    
    def compile_with_debug_source(self, source_code: str, filename: str, function_name: str) -> Any:
        """
        Compile source code with debug information.
        
        Args:
            source_code: Source code to compile
            filename: Filename to use for compilation
            function_name: Name of the main function in the source
            
        Returns:
            Compiled code object
        """
        try:
            # Parse the source code into an AST to preserve line numbers
            tree = ast.parse(source_code, filename=filename)
            # Compile the AST directly to preserve line number information
            return compile(tree, filename, 'exec')
        except Exception:
            # Fallback to default compilation
            return compile(source_code, '<macro_expanded>', 'exec')
    
    def cleanup(self):
        """Clean up temporary files (optional)."""
        # We don't automatically clean up the macro_expanded_source directory
        # as it might be useful for debugging
        pass

    def get_debug_file(self, function_name: str) -> str:
        """Get the debug file path for a function."""
        # Find the most recent file with this function name
        for file_info in reversed(self.source_files.values()):
            if file_info['function_name'] == function_name:
                return file_info['path']
        return None

    def list_debug_files(self) -> Dict[str, dict]:
        """List all debug files created."""
        return self.source_files.copy()


# Global debugger instance
macro_debugger = MacroSourceDebugger()