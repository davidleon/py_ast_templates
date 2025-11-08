from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Any, Optional
import ast

@dataclass
class SourceLocation:
    """Represents a location in a source file."""
    filename: str
    lineno: int
    col_offset: int

@dataclass
class SourceReference:
    """Represents a reference to a piece of original source code."""
    filename: str
    lineno: int
    col_offset: int
    end_lineno: int
    end_col_offset: int
    original_text: str
    macro_name: Optional[str] = None

@dataclass
class MacroExpansion:
    """Represents a single macro expansion event."""
    macro_name: str
    original_location: SourceLocation
    template_args: Dict[str, Any]
    expanded_nodes: List[ast.AST] = field(default_factory=list)

@dataclass
class LineMapping:
    """Represents the mapping between original and expanded source code."""
    original_to_expanded: Dict[Tuple[str, int], List[Tuple[str, int]]] = field(default_factory=dict)
    expanded_to_original: Dict[Tuple[str, int], Tuple[str, int]] = field(default_factory=dict)

@dataclass
class MacroDebugInfo:
    """Container for all debugging information for a single expansion."""
    macro_expansions: List[MacroExpansion] = field(default_factory=list)
    source_mappings: Dict[str, LineMapping] = field(default_factory=dict)
    
    def __iter__(self):
        """Make MacroDebugInfo iterable by converting to the expected tuple format."""
        # Convert to the old format: list of tuples (generated_start_lineno, original_filepath, original_lineno, macro_name)
        result = []
        for expansion in self.macro_expansions:
            # For each expansion, we need to extract the mapping information
            # This is a simplified conversion - in reality, we might need more complex mapping
            if expansion.original_location:
                result.append((
                    1,  # generated_start_lineno (placeholder)
                    expansion.original_location.filename,
                    expansion.original_location.lineno,
                    expansion.macro_name
                ))
        return iter(result)
    
    def to_json_serializable(self):
        """Convert to JSON serializable format."""
        return {
            'macro_expansions': [
                {
                    'macro_name': expansion.macro_name,
                    'original_location': {
                        'filename': expansion.original_location.filename if expansion.original_location else None,
                        'lineno': expansion.original_location.lineno if expansion.original_location else None,
                        'col_offset': expansion.original_location.col_offset if expansion.original_location else None
                    } if expansion.original_location else None,
                    'template_args': str(expansion.template_args),  # Convert to string to avoid serialization issues
                    'expanded_nodes': [type(node).__name__ for node in expansion.expanded_nodes]  # Just the type names
                }
                for expansion in self.macro_expansions
            ],
            'source_mappings': {
                key: {
                    'original_filename': mapping.original_filename,
                    'original_start_line': mapping.original_start_line,
                    'original_end_line': mapping.original_end_line,
                    'generated_start_line': mapping.generated_start_line,
                    'generated_end_line': mapping.generated_end_line
                }
                for key, mapping in self.source_mappings.items()
            }
        }
    
    def to_legacy_format(self):
        """Convert to the legacy format expected by tests (list of tuples)."""
        # Convert to list of tuples (generated_start_lineno, original_filepath, original_lineno, macro_name)
        result = []
        for expansion in self.macro_expansions:
            if expansion.original_location:
                result.append((
                    1,  # generated_start_lineno (this is a placeholder, real value would depend on context)
                    expansion.original_location.filename,
                    expansion.original_location.lineno,
                    expansion.macro_name
                ))
        return result

import contextlib
from typing import List, Dict, Any, Optional
import ast

class MacroContext:
    """
    The context object available to macros as __macro_context__, providing
    access to source information and control over the expansion process.
    """
    def __init__(self, original_location: "SourceLocation", macro_args: Dict[str, Any], source_code: str):
        self.original_location = original_location
        self._macro_args = macro_args
        self._source_code_lines = source_code.splitlines()
        self.debug_info = {}
        self._source_code = source_code

    def get_original_source_lines(self) -> List[str]:
        """Returns the full original source code as a list of lines."""
        return self._source_code_lines

    def get_original_source_text(self, start_line: int, end_line: int = None) -> str:
        """
        Returns the original source text for the specified line range.
        
        Args:
            start_line: Starting line number (1-indexed)
            end_line: Ending line number (1-indexed, inclusive). If None, returns just the start_line.
        """
        if end_line is None:
            end_line = start_line
        # Convert to 0-indexed and handle bounds
        start_idx = max(0, start_line - 1)
        end_idx = min(len(self._source_code_lines), end_line)
        return '\n'.join(self._source_code_lines[start_idx:end_idx])

    @property
    def original_lineno(self) -> int:
        """The line number where the macro was called."""
        return self.original_location.lineno

    @property
    def original_filename(self) -> str:
        """The filename where the macro was called."""
        return self.original_location.filename

    def get_macro_args(self) -> Dict[str, Any]:
        """Returns the arguments passed to the macro."""
        return self._macro_args

    def register_debug_info(self, info: Dict[str, Any]):
        """Allows a macro to register its own debugging metadata."""
        self.debug_info.update(info)

    @contextlib.contextmanager
    def preserve_line_numbers(self):
        """A context manager to signal that line numbers should be preserved."""
        # The expansion engine will check for this attribute.
        self._preserve_lines = True
        yield
        self._preserve_lines = False

    @contextlib.contextmanager
    def offset_line_numbers(self, start: int):
        """A context manager to offset generated line numbers relative to a start line."""
        self._offset_lines = start
        yield
        self._offset_lines = None

    def map_line(self, lineno: int) -> int:
        """Manually map a line number based on the current context."""
        if hasattr(self, '_offset_lines') and self._offset_lines is not None:
            return self._offset_lines + lineno
        return lineno

    def create_source_reference(self, node: ast.AST, macro_name: str = None) -> "SourceReference":
        """
        Create a SourceReference for an AST node based on the current macro context.
        
        Args:
            node: The AST node to create a reference for
            macro_name: Optional name of the macro that generated this node
            
        Returns:
            A SourceReference object with location information
        """
        lineno = getattr(node, 'lineno', self.original_location.lineno)
        col_offset = getattr(node, 'col_offset', self.original_location.col_offset)
        end_lineno = getattr(node, 'end_lineno', lineno)
        end_col_offset = getattr(node, 'end_col_offset', col_offset + 1)
        
        # Get the original source text for this node if possible
        original_text = ""
        if 1 <= lineno <= len(self._source_code_lines):
            original_text = self._source_code_lines[lineno - 1]
            
        return SourceReference(
            filename=self.original_location.filename,
            lineno=lineno,
            col_offset=col_offset,
            end_lineno=end_lineno,
            end_col_offset=end_col_offset,
            original_text=original_text,
            macro_name=macro_name or getattr(self, '_current_macro_name', None)
        )

class MacroDebugAdapter:
    """
    Provides a high-level API for debuggers to access macro expansion information.
    """
    def __init__(self, debug_info: "MacroDebugInfo"):
        self.debug_info = debug_info
        self._build_mappings()

    def _build_mappings(self):
        """Pre-builds mappings for efficient lookups."""
        self.expanded_to_original = {}
        if self.debug_info.source_mappings:
            for mapping in self.debug_info.source_mappings.values():
                self.expanded_to_original.update(mapping.expanded_to_original)

    def get_original_location(self, expanded_file: str, line: int) -> "Optional[SourceLocation]":
        """Maps an expanded code location back to its original source."""
        original_loc_tuple = self.expanded_to_original.get((expanded_file, line))
        if original_loc_tuple:
            return SourceLocation(filename=original_loc_tuple[0], lineno=original_loc_tuple[1], col_offset=0)
        return None

    def get_macro_trace(self, location: "SourceLocation") -> "List[MacroExpansion]":
        """Gets the chain of macros that generated the code at the given location."""
        trace = []
        for expansion in self.debug_info.macro_expansions:
            for node in expansion.expanded_nodes:
                if hasattr(node, '_source_ref') and node._source_ref:
                    ref = node._source_ref
                    if (ref.filename == location.filename and
                        ref.lineno <= location.lineno <= ref.end_lineno):
                        trace.append(expansion)
        return trace

    def get_macro_expansion_at_line(self, filename: str, line: int) -> "Optional[MacroExpansion]":
        """
        Gets the macro expansion that generated code at the specified location.
        
        Args:
            filename: The filename to search in
            line: The line number (1-indexed)
            
        Returns:
            The MacroExpansion object if found, None otherwise
        """
        for expansion in self.debug_info.macro_expansions:
            # Check if this expansion's original location matches
            if (expansion.original_location.filename == filename and 
                expansion.original_location.lineno == line):
                return expansion
                
            # Check if any of the expanded nodes reference this location
            for node in expansion.expanded_nodes:
                if hasattr(node, '_source_ref') and node._source_ref:
                    ref = node._source_ref
                    if (ref.filename == filename and 
                        ref.lineno <= line <= ref.end_lineno):
                        return expansion
        return None

    def get_all_expansions_for_macro(self, macro_name: str) -> "List[MacroExpansion]":
        """
        Gets all expansions for a specific macro name.
        
        Args:
            macro_name: The name of the macro to search for
            
        Returns:
            A list of MacroExpansion objects
        """
        expansions = []
        for expansion in self.debug_info.macro_expansions:
            if macro_name in expansion.macro_name:
                expansions.append(expansion)
        return expansions

    def get_expanded_code_snippet(self, expansion: "MacroExpansion", context_lines: int = 2) -> str:
        """
        Gets a code snippet of the expanded nodes with context.
        
        Args:
            expansion: The MacroExpansion to get code for
            context_lines: Number of context lines to include
            
        Returns:
            A string representation of the expanded code
        """
        if not expansion.expanded_nodes:
            return ""
            
        # For simplicity, we'll just show the AST nodes as strings
        # In a real implementation, this would unpase the nodes
        lines = []
        for i, node in enumerate(expansion.expanded_nodes):
            lines.append(f"  [{i+1}] {ast.dump(node)}")
        return '\n'.join(lines)