# py_ast_templates/__init__.py

# Core API
from .core import (
    Placeholder,
    literal_quote,
    ASTTemplate,
    ast_template,
    structure_template
)

# Quoting and AST Accumulation
from .quoting import (
    AST_ACCUMULATOR_BLOCK,
    QUASI_QUOTE_BLOCK,
    quasi_quote_literal,
    _evaluate_ast_node,
    _handle_function_call_arg,
    _handle_list_arg,
    _handle_name_arg,
    _handle_ast_node_arg
)

# Capture Code feature
from .capture_code import (
    CAPTURE_CODE,
    capture_code_block
)

# Hygiene
from .hygiene import (
    UniqueName,
    gensym,
    _HygienicSubstituter
)

# Macro System
from .macro_system import (
    MacroExpander
)

# Registry
from .registry import (
    template_registry,
    macro_template,
    macro_template_class
)

# Transformer
from .transformer import (
    ContextSplicer
)

# Compiler
from .compiler import (
    compile_ast,
    exec_ast
)

# Meta-Macro System
from .meta import (
    meta_macro_transform,
    meta_macro_registry,
    MetaMacroRegistry,
    MetaMacroTransformer
)

# Extension Macro System
from .extension_macro import (
    macro_extension,
    extension_macro_registry,
    ExtensionMacroRegistry,
    ExtensionMacroTransformer
)

# Generic Extension Macro System
from .generic_extension_macro import (
    generic_macro_extension,
    generic_extension_registry,
    GenericExtensionMacroRegistry,
    GenericExtensionMacroTransformer
)

__all__ = [
    # Core API
    'Placeholder',
    'literal_quote',
    'ASTTemplate',
    'ast_template',
    'structure_template',
    
    # Quoting and AST Accumulation
    'AST_ACCUMULATOR_BLOCK',
    'QUASI_QUOTE_BLOCK',
    'quasi_quote_literal',
    '_evaluate_ast_node',
    '_handle_function_call_arg',
    '_handle_list_arg',
    '_handle_name_arg',
    '_handle_ast_node_arg',
    
    # Capture Code feature
    'CAPTURE_CODE',
    'capture_code_block',
    
    # Hygiene
    'UniqueName',
    'gensym',
    '_HygienicSubstituter',
    
    # Macro System
    'MacroExpander',
    
    # Registry
    'template_registry',
    'macro_template',
    'macro_template_class',
    
    # Transformer
    'ContextSplicer',
    
    # Compiler
    'compile_ast',
    'exec_ast',
    
    # Meta-Macro System
    'meta_macro_transform',
    'meta_macro_registry',
    'MetaMacroRegistry',
    'MetaMacroTransformer',
    
    # Extension Macro System
    'macro_extension',
    'extension_macro_registry',
    'ExtensionMacroRegistry',
    'ExtensionMacroTransformer',
    
    # Generic Extension Macro System
    'generic_macro_extension',
    'generic_extension_registry',
    'GenericExtensionMacroRegistry',
    'GenericExtensionMacroTransformer',
]