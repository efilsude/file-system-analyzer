"""Verify the Min-Heap analysis against the sort-all-candidates baseline.

The baseline lives in ``benchmarks/compare_largest_files.py`` and is used for
measurement only; these tests guarantee that the application's bounded
Min-Heap agrees with it, so the report's comparison rests on equal outputs.
"""

from __future__ import annotations

import pytest

from backend.algorithms.disk_analyzer import find_largest_files
from backend.core.tree_operations import dfs
from benchmarks.compare_largest_files import (
    build_synthetic_tree,
    largest_files_sorted_list,
)


def _ids(nodes) -> list[str]:
    return [node.id for node in nodes]


@pytest.mark.parametrize("file_count", [1, 7, 100, 500])
def test_methods_return_identical_results_for_distinct_sizes(file_count: int) -> None:
    nodes = list(dfs(build_synthetic_tree(file_count, seed=20251218).get_root()))

    heap_result = find_largest_files(nodes, 10)
    list_result = largest_files_sorted_list(nodes, 10)

    assert _ids(heap_result) == _ids(list_result)
    assert [node.size for node in heap_result] == [node.size for node in list_result]


def test_methods_return_all_files_when_fewer_than_n_exist() -> None:
    nodes = list(dfs(build_synthetic_tree(4, seed=7).get_root()))

    heap_result = find_largest_files(nodes, 10)
    list_result = largest_files_sorted_list(nodes, 10)

    assert len(heap_result) == 4
    assert _ids(heap_result) == _ids(list_result)


def test_equal_sizes_yield_equal_size_sequences() -> None:
    """With ties the chosen files may differ, but the sizes returned must not."""
    nodes = list(
        dfs(build_synthetic_tree(200, seed=20251218, distinct_sizes=False).get_root())
    )

    heap_sizes = [node.size for node in find_largest_files(nodes, 10)]
    list_sizes = [node.size for node in largest_files_sorted_list(nodes, 10)]

    assert heap_sizes == list_sizes
    assert heap_sizes == sorted(heap_sizes, reverse=True)


def test_sorted_list_baseline_rejects_invalid_n() -> None:
    nodes = list(dfs(build_synthetic_tree(10, seed=1).get_root()))

    with pytest.raises(ValueError):
        largest_files_sorted_list(nodes, 0)
    with pytest.raises(TypeError):
        largest_files_sorted_list(nodes, True)
