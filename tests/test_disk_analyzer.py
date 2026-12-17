from types import SimpleNamespace
from typing import Iterator

import pytest

from backend.algorithms.disk_analyzer import (
    calculate_disk_statistics,
    find_largest_files,
    get_folder_sizes,
)
from backend.algorithms.path_utils import get_full_path


def make_node(
    name: str,
    parent: SimpleNamespace | None = None,
    *,
    node_type: str = "folder",
    size: int = 0,
) -> SimpleNamespace:
    node = SimpleNamespace(
        name=name,
        type=node_type,
        size=size,
        parent=parent,
        children=[],
    )
    if parent is not None:
        parent.children.append(node)
    return node


def dfs_nodes(root: SimpleNamespace) -> Iterator[SimpleNamespace]:
    yield root
    for child in root.children:
        yield from dfs_nodes(child)


def test_root_path_uses_virtual_drive_format() -> None:
    root = make_node("C:")

    assert get_full_path(root) == "C:/"


def test_single_folder_path() -> None:
    root = make_node("C:")
    folder = make_node("Documents", root)

    assert get_full_path(folder) == "C:/Documents"


def test_nested_folder_and_file_path() -> None:
    root = make_node("C:")
    documents = make_node("Documents", root)
    projects = make_node("Projects", documents)
    file_node = make_node("project.py", projects, node_type="file")

    assert get_full_path(file_node) == "C:/Documents/Projects/project.py"


def test_path_is_calculated_for_a_deep_tree() -> None:
    root = make_node("C:")
    names = [f"folder_{index}" for index in range(100)]
    current = root
    for name in names:
        current = make_node(name, current)

    assert get_full_path(current) == "C:/" + "/".join(names)


def test_path_reflects_updated_parent_reference() -> None:
    root = make_node("C:")
    old_parent = make_node("Old", root)
    new_parent = make_node("New", root)
    file_node = make_node("report.txt", old_parent)

    assert get_full_path(file_node) == "C:/Old/report.txt"

    file_node.parent = new_parent

    assert get_full_path(file_node) == "C:/New/report.txt"


def test_none_node_is_rejected() -> None:
    with pytest.raises(ValueError, match="must not be None"):
        get_full_path(None)


def test_node_without_required_attributes_is_rejected() -> None:
    invalid_node = SimpleNamespace(name="incomplete")

    with pytest.raises(TypeError, match="name.*parent"):
        get_full_path(invalid_node)


def test_cyclic_parent_references_are_rejected() -> None:
    first = make_node("first")
    second = make_node("second", first)
    first.parent = second

    with pytest.raises(ValueError, match="cycle"):
        get_full_path(first)


def test_find_largest_one_file() -> None:
    root = make_node("C:")
    make_node("small.txt", root, node_type="file", size=4)
    largest = make_node("large.txt", root, node_type="file", size=12)
    make_node("medium.txt", root, node_type="file", size=8)

    assert find_largest_files(dfs_nodes(root), 1) == [largest]


def test_find_largest_five_files_in_descending_size_order() -> None:
    root = make_node("C:")
    sizes = [4, 17, 8, 25, 3, 19, 11]
    files = [
        make_node(f"file_{index}.txt", root, node_type="file", size=size)
        for index, size in enumerate(sizes)
    ]

    result = find_largest_files(dfs_nodes(root), 5)

    assert [node.size for node in result] == [25, 19, 17, 11, 8]
    assert all(node in files for node in result)


def test_find_largest_more_files_than_available_returns_all_files() -> None:
    root = make_node("C:")
    files = [
        make_node("first.txt", root, node_type="file", size=4),
        make_node("second.txt", root, node_type="file", size=9),
    ]

    result = find_largest_files(dfs_nodes(root), 5)

    assert len(result) == len(files)
    assert {id(node) for node in result} == {id(node) for node in files}


def test_find_largest_files_returns_empty_for_empty_input() -> None:
    assert find_largest_files([], 3) == []


def test_find_largest_files_returns_empty_when_there_are_only_folders() -> None:
    root = make_node("C:")
    make_node("Documents", root)
    make_node("Pictures", root)

    assert find_largest_files(dfs_nodes(root), 2) == []


def test_equal_size_files_do_not_replace_existing_candidates() -> None:
    root = make_node("C:")
    first = make_node("first.txt", root, node_type="file", size=7)
    second = make_node("second.txt", root, node_type="file", size=7)
    make_node("third.txt", root, node_type="file", size=7)

    result = find_largest_files(dfs_nodes(root), 2)

    assert len(result) == 2
    assert {id(node) for node in result} == {id(first), id(second)}


def test_zero_byte_files_can_be_returned() -> None:
    root = make_node("C:")
    files = [
        make_node(f"empty_{index}.txt", root, node_type="file", size=0)
        for index in range(3)
    ]

    result = find_largest_files(dfs_nodes(root), 3)

    assert len(result) == len(files)
    assert all(node.size == 0 for node in result)


@pytest.mark.parametrize("k", [0, -1])
def test_find_largest_rejects_non_positive_k(k: int) -> None:
    with pytest.raises(ValueError, match="greater than zero"):
        find_largest_files([], k)


@pytest.mark.parametrize("k", [True, False, 1.5, "2", None])
def test_find_largest_rejects_invalid_k_types(k: object) -> None:
    with pytest.raises(TypeError, match="integer"):
        find_largest_files([], k)


@pytest.mark.parametrize("size", [-1, -20])
def test_find_largest_rejects_negative_file_sizes(size: int) -> None:
    root = make_node("C:")
    make_node("invalid.txt", root, node_type="file", size=size)

    with pytest.raises(ValueError, match="non-negative"):
        find_largest_files(dfs_nodes(root), 1)


@pytest.mark.parametrize("size", [True, 1.5, "12"])
def test_find_largest_rejects_non_integer_file_sizes(size: object) -> None:
    root = make_node("C:")
    make_node("invalid.txt", root, node_type="file", size=size)

    with pytest.raises(TypeError, match="integer"):
        find_largest_files(dfs_nodes(root), 1)


def test_find_largest_files_across_folders_in_dfs_order() -> None:
    root = make_node("C:")
    documents = make_node("Documents", root)
    downloads = make_node("Downloads", root)
    make_node("small.txt", documents, node_type="file", size=2)
    largest = make_node("large.txt", downloads, node_type="file", size=15)
    make_node("medium.txt", documents, node_type="file", size=9)

    assert find_largest_files(dfs_nodes(root), 1) == [largest]


def test_find_largest_matches_independent_sorted_oracle() -> None:
    root = make_node("C:")
    sizes = [21, 5, 14, 33, 2, 18, 27, 9]
    files = [
        make_node(f"file_{index}.txt", root, node_type="file", size=size)
        for index, size in enumerate(sizes)
    ]
    expected = sorted(files, key=lambda node: node.size, reverse=True)[:4]

    result = find_largest_files(dfs_nodes(root), 4)

    assert {id(node) for node in result} == {id(node) for node in expected}
    assert [node.size for node in result] == sorted(
        (node.size for node in result), reverse=True
    )


def test_calculate_disk_statistics_counts_file_sizes_and_root_folder() -> None:
    root = make_node("C:")
    documents = make_node("Documents", root)
    projects = make_node("Projects", documents)
    make_node("notes.txt", documents, node_type="file", size=6)
    make_node("app.py", projects, node_type="file", size=11)

    assert calculate_disk_statistics(dfs_nodes(root)) == {
        "total_size": 17,
        "file_count": 2,
        "folder_count": 3,
    }


def test_calculate_disk_statistics_returns_zeros_for_empty_input() -> None:
    assert calculate_disk_statistics([]) == {
        "total_size": 0,
        "file_count": 0,
        "folder_count": 0,
    }


def test_calculate_disk_statistics_ignores_folder_sizes() -> None:
    root = make_node("C:", size=1000)
    make_node("Empty", root, size=500)

    assert calculate_disk_statistics(dfs_nodes(root)) == {
        "total_size": 0,
        "file_count": 0,
        "folder_count": 2,
    }


def test_get_folder_sizes_returns_zero_for_empty_folder() -> None:
    root = make_node("C:")

    result = get_folder_sizes(
        dfs_nodes(root),
        size_calculator=lambda node: node.size,
    )

    assert len(result) == 1
    assert result[0][0] is root
    assert result[0][1] == 0


def test_get_folder_sizes_handles_multiple_nested_folders() -> None:
    root = make_node("C:", size=14)
    documents = make_node("Documents", root, size=14)
    empty = make_node("Empty", root, size=0)
    projects = make_node("Projects", documents, size=14)
    make_node("app.py", projects, node_type="file", size=14)

    result = get_folder_sizes(
        dfs_nodes(root),
        size_calculator=lambda node: node.size,
    )

    assert [size for _, size in result] == [14, 14, 14, 0]
    assert [node for node, _ in result] == [root, documents, projects, empty]


def test_get_folder_sizes_calls_calculator_only_for_folders() -> None:
    root = make_node("C:", size=8)
    folder = make_node("Documents", root, size=8)
    make_node("notes.txt", folder, node_type="file", size=8)
    called_nodes: list[SimpleNamespace] = []

    def size_calculator(node: SimpleNamespace) -> int:
        called_nodes.append(node)
        return node.size

    get_folder_sizes(dfs_nodes(root), size_calculator)

    assert called_nodes == [root, folder]