import ast
from .debug import SourceReference
from typing import Optional, Any

def create_node(node_type, *args, source_ref: Optional[SourceReference] = None, **kwargs):
    """
    A factory function for creating AST nodes with an attached source reference.
    
    Args:
        node_type: The AST node type to create (e.g., ast.FunctionDef)
        *args: Positional arguments for the node constructor
        source_ref: Optional SourceReference to attach to the node
        **kwargs: Keyword arguments for the node constructor
        
    Returns:
        An AST node with an optional _source_ref attribute
    """
    node = node_type(*args, **kwargs)
    if source_ref:
        setattr(node, '_source_ref', source_ref)
    return node

# Add specific factory functions for common node types
def FunctionDef(name: str, args: ast.arguments, body: list, decorator_list: list = None, 
                returns: Any = None, source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware FunctionDef node."""
    return create_node(ast.FunctionDef, name=name, args=args, body=body, 
                      decorator_list=decorator_list or [], returns=returns, 
                      source_ref=source_ref, **kwargs)

def AsyncFunctionDef(name: str, args: ast.arguments, body: list, decorator_list: list = None, 
                     returns: Any = None, source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware AsyncFunctionDef node."""
    return create_node(ast.AsyncFunctionDef, name=name, args=args, body=body, 
                      decorator_list=decorator_list or [], returns=returns, 
                      source_ref=source_ref, **kwargs)

def Assign(targets: list, value: ast.AST, type_comment: str = None, 
           source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware Assign node."""
    return create_node(ast.Assign, targets=targets, value=value, 
                      type_comment=type_comment, source_ref=source_ref, **kwargs)

def Call(func: ast.AST, args: list = None, keywords: list = None, 
         source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware Call node."""
    return create_node(ast.Call, func=func, args=args or [], keywords=keywords or [], 
                      source_ref=source_ref, **kwargs)

def If(test: ast.AST, body: list, orelse: list = None, 
       source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware If node."""
    return create_node(ast.If, test=test, body=body, orelse=orelse or [], 
                      source_ref=source_ref, **kwargs)

def For(target: ast.AST, iter: ast.AST, body: list, orelse: list = None, 
        source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware For node."""
    return create_node(ast.For, target=target, iter=iter, body=body, orelse=orelse or [], 
                      source_ref=source_ref, **kwargs)

def While(test: ast.AST, body: list, orelse: list = None, 
          source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware While node."""
    return create_node(ast.While, test=test, body=body, orelse=orelse or [], 
                      source_ref=source_ref, **kwargs)

def Return(value: ast.AST = None, source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware Return node."""
    return create_node(ast.Return, value=value, source_ref=source_ref, **kwargs)

def Expr(value: ast.AST, source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware Expr node."""
    return create_node(ast.Expr, value=value, source_ref=source_ref, **kwargs)

def Constant(value: Any, source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware Constant node."""
    return create_node(ast.Constant, value=value, source_ref=source_ref, **kwargs)

def Name(id: str, ctx: ast.expr_context = None, source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware Name node."""
    ctx = ctx or ast.Load()
    return create_node(ast.Name, id=id, ctx=ctx, source_ref=source_ref, **kwargs)

def Attribute(value: ast.AST, attr: str, ctx: ast.expr_context = None, 
              source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware Attribute node."""
    ctx = ctx or ast.Load()
    return create_node(ast.Attribute, value=value, attr=attr, ctx=ctx, 
                      source_ref=source_ref, **kwargs)

def List(elts: list, ctx: ast.expr_context = None, source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware List node."""
    ctx = ctx or ast.Load()
    return create_node(ast.List, elts=elts, ctx=ctx, source_ref=source_ref, **kwargs)

def Tuple(elts: list, ctx: ast.expr_context = None, source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware Tuple node."""
    ctx = ctx or ast.Load()
    return create_node(ast.Tuple, elts=elts, ctx=ctx, source_ref=source_ref, **kwargs)

def Dict(keys: list, values: list, source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware Dict node."""
    return create_node(ast.Dict, keys=keys, values=values, source_ref=source_ref, **kwargs)

def Import(names: list, source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware Import node."""
    return create_node(ast.Import, names=names, source_ref=source_ref, **kwargs)

def ImportFrom(module: str, names: list, level: int = 0, 
               source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware ImportFrom node."""
    return create_node(ast.ImportFrom, module=module, names=names, level=level, 
                      source_ref=source_ref, **kwargs)

def With(items: list, body: list, type_comment: str = None, 
         source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware With node."""
    return create_node(ast.With, items=items, body=body, type_comment=type_comment, 
                      source_ref=source_ref, **kwargs)

def Try(body: list, handlers: list, orelse: list = None, finalbody: list = None, 
        source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware Try node."""
    return create_node(ast.Try, body=body, handlers=handlers, 
                      orelse=orelse or [], finalbody=finalbody or [], 
                      source_ref=source_ref, **kwargs)

def Raise(exc: ast.AST = None, cause: ast.AST = None, 
          source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware Raise node."""
    return create_node(ast.Raise, exc=exc, cause=cause, source_ref=source_ref, **kwargs)

def Assert(test: ast.AST, msg: ast.AST = None, 
           source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware Assert node."""
    return create_node(ast.Assert, test=test, msg=msg, source_ref=source_ref, **kwargs)

def Pass(source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware Pass node."""
    return create_node(ast.Pass, source_ref=source_ref, **kwargs)

def Break(source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware Break node."""
    return create_node(ast.Break, source_ref=source_ref, **kwargs)

def Continue(source_ref: Optional[SourceReference] = None, **kwargs):
    """Create a source-aware Continue node."""
    return create_node(ast.Continue, source_ref=source_ref, **kwargs)

# Utility functions for working with source-aware AST nodes
def attach_source_reference(node: ast.AST, source_ref: SourceReference) -> ast.AST:
    """
    Attach a source reference to an existing AST node.
    
    Args:
        node: The AST node to attach the reference to
        source_ref: The SourceReference to attach
        
    Returns:
        The same node with the source reference attached
    """
    setattr(node, '_source_ref', source_ref)
    return node

def get_source_reference(node: ast.AST) -> Optional[SourceReference]:
    """
    Get the source reference attached to an AST node.
    
    Args:
        node: The AST node to get the reference from
        
    Returns:
        The SourceReference if attached, None otherwise
    """
    return getattr(node, '_source_ref', None)

def has_source_reference(node: ast.AST) -> bool:
    """
    Check if an AST node has a source reference attached.
    
    Args:
        node: The AST node to check
        
    Returns:
        True if the node has a source reference, False otherwise
    """
    return hasattr(node, '_source_ref')