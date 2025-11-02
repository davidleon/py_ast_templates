from typing import Optional, Dict, Any

class MacroContext:
    """
    A container for global, persistent, non-hygienic state shared across macro expansions
    within the same compilation unit.
    """
    def __init__(self):
        self._data: Dict[str, Any] = {}

    def __getattr__(self, name: str) -> Any:
        if name in self._data:
            return self._data[name]
        raise AttributeError(f"'MacroContext' object has no attribute '{name}'")

    def __setattr__(self, name: str, value: Any):
        if name == '_data':
            super().__setattr__(name, value)
        else:
            self._data[name] = value

    def __contains__(self, key: str) -> bool:
        return key in self._data

    def __getitem__(self, key: str) -> Any:
        return self._data[key]

    def __setitem__(self, key: str, value: Any):
        self._data[key] = value

# Global instance of MacroContext, managed by MacroExpander
_current_macro_context: Optional['MacroContext'] = None

def get_global_macro_context() -> MacroContext:
    """
    Returns the single, persistent MacroContext instance for the current compilation.
    """
    if _current_macro_context is None:
        raise RuntimeError("MacroContext is not initialized. This function should only be called during macro expansion.")
    return _current_macro_context