from dataclasses import dataclass, field
from typing import List

@dataclass
class SourceMapEntry:
    template_name: str
    template_line: int
    generated_line: int
    template_file: str = None  # Path to the file containing the macro definition

@dataclass
class SourceMap:
    _entries: List[SourceMapEntry] = field(default_factory=list)

    def add_entry(self, template_name: str, template_line: int, generated_line: int):
        self._entries.append(SourceMapEntry(template_name, template_line, generated_line))

    def get_template_line(self, generated_line: int) -> int | None:
        for entry in self._entries:
            if entry.generated_line == generated_line:
                return entry.template_line
        return None

    def get_generated_line(self, template_line: int) -> int | None:
        for entry in self._entries:
            if entry.template_line == template_line:
                return entry.generated_line
        return None