import ast
import uuid
from typing import Any, Dict

class UniqueName:
    """A wrapper to hold a globally unique identifier string."""
    def __init__(self, prefix: str):
        self.id = f"__{prefix}_{uuid.uuid4().hex[:8]}__"

    def __repr__(self):
        return f"UniqueName('{self.id}')"

def gensym(prefix: str = "temp") -> UniqueName:
    """Generates a unique identifier object."""
    return UniqueName(prefix)

class _HygienicSubstituter(ast.NodeTransformer):
    def __init__(self, old_name, new_name):
        self.old_name = old_name
        self.new_name = new_name
        super().__init__()

    def visit_Name(self, node: ast.Name):
        if node.id == self.old_name:
            return ast.Call(
                func=ast.Name(id='__PPTMS_HYGIENIC_SUBSTITUTION__', ctx=ast.Load()),
                args=[ast.Constant(value=self.new_name), ast.Constant(value=node.ctx.__class__.__name__)], # NOTE: Brittle dependency on exact string names of AST context classes.
                keywords=[]
            )
        return self.generic_visit(node)