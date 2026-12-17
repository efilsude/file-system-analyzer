"""General tree traversal and recursive calculations."""

from __future__ import annotations

from collections.abc import Callable, Iterator

from .node import Node


def calculate_size(node: Node) -> int:
    """Calculate a node's current size recursively in O(V) time."""
    if node.is_file:
        return node.size
    return sum(calculate_size(child) for child in node.children)


def dfs(node: Node) -> Iterator[Node]:
    """Yield nodes in depth-first, pre-order traversal."""
    yield node
    for child in node.children:
        yield from dfs(child)


def find_by_name(root: Node, name: str) -> list[Node]:
    """Return all nodes with the given name using DFS."""
    return [node for node in dfs(root) if node.name == name]


def collect_files(root: Node) -> list[Node]:
    """Return every file below a node using DFS."""
    return [node for node in dfs(root) if node.is_file]


def walk_tree(root: Node, visitor: Callable[[Node], None]) -> None:
    """Visit each node in DFS order with the supplied callback."""
    for node in dfs(root):
        visitor(node)
