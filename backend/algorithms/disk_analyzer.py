"""Disk analysis over nodes yielded by the core module's DFS traversal.

These functions do not create or traverse a tree. Callers pass the Node
objects produced by Member 1's DFS. Returned Nodes remain unchanged; callers
can use ``path_utils.get_full_path(node)`` when a virtual path is needed.
"""

from collections.abc import Callable, Iterable
from typing import TypeVar

from backend.algorithms.min_heap import MinHeap


NodeT = TypeVar("NodeT")
_MISSING = object()


def _get_node_type(node: object) -> str:
    node_type = getattr(node, "type", _MISSING)
    if node_type is _MISSING:
        raise TypeError("each node must provide a 'type' attribute")
    if not isinstance(node_type, str):
        raise TypeError("node type must be a string")
    if node_type not in ("file", "folder"):
        raise ValueError(f"unsupported node type: {node_type!r}")
    return node_type


def _get_file_size(node: object) -> int:
    size = getattr(node, "size", _MISSING)
    if size is _MISSING:
        raise TypeError("file nodes must provide an integer size")
    if isinstance(size, bool) or not isinstance(size, int):
        raise TypeError("file size must be an integer")
    if size < 0:
        raise ValueError("file size must be non-negative")
    return size


def find_largest_files(nodes: Iterable[NodeT], k: int) -> list[NodeT]:
    """Return up to ``k`` largest file Nodes from an externally supplied DFS.

    The input iterable must yield the Nodes visited by the core module's DFS.
    A bounded MinHeap retains candidates as ``(size, sequence, node)`` tuples,
    so Node objects are never used to break equal-size comparisons. Equal-size
    files do not replace candidates already in the heap. Nodes are extracted
    from the heap and the result list is reversed (not sorted) into descending
    size order.

    For V visited nodes and K requested results, traversal and heap work take
    O(V log K) in the worst case; extracting and reversing the results adds
    O(K), which is included in that bound.
    """
    if isinstance(k, bool) or not isinstance(k, int):
        raise TypeError("k must be an integer")
    if k <= 0:
        raise ValueError("k must be greater than zero")

    candidates: MinHeap[tuple[int, int, NodeT]] = MinHeap(k)
    for sequence, node in enumerate(nodes):
        if _get_node_type(node) != "file":
            continue

        size = _get_file_size(node)
        candidate = (size, sequence, node)
        if len(candidates) < k:
            candidates.insert(candidate)
        elif size > candidates.peek()[0]:
            candidates.extract_min()
            candidates.insert(candidate)

    largest_files: list[NodeT] = []
    while len(candidates) > 0:
        largest_files.append(candidates.extract_min()[2])
    largest_files.reverse()
    return largest_files


def calculate_disk_statistics(nodes: Iterable[object]) -> dict[str, int]:
    """Count files and folders and sum file sizes in a supplied DFS sequence.

    Every folder Node is counted, including the root folder. Folder ``size``
    fields are ignored; only file sizes contribute to ``total_size``.
    The operation takes O(V) time and O(1) auxiliary space.
    """
    statistics = {
        "total_size": 0,
        "file_count": 0,
        "folder_count": 0,
    }

    for node in nodes:
        if _get_node_type(node) == "folder":
            statistics["folder_count"] += 1
            continue

        statistics["total_size"] += _get_file_size(node)
        statistics["file_count"] += 1

    return statistics


def get_folder_sizes(
    nodes: Iterable[NodeT],
    size_calculator: Callable[[NodeT], int],
) -> list[tuple[NodeT, int]]:
    """Return each folder Node with its size from the supplied callback.

    The iterable is expected to contain Nodes yielded by the core module's
    DFS. Recursive size calculation is delegated to ``size_calculator`` (for
    example, Member 1's ``calculate_size``); this function does not implement
    or duplicate that algorithm. With F folders and callback cost C, it takes
    O(V + F * C) time and O(F) space for its result.
    """
    folder_sizes: list[tuple[NodeT, int]] = []
    for node in nodes:
        if _get_node_type(node) == "folder":
            folder_sizes.append((node, size_calculator(node)))
    return folder_sizes