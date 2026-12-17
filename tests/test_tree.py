import pytest

from backend.core.file_system import (
    DuplicateNameError,
    FileSystem,
    InvalidOperationError,
    NodeNotFoundError,
)
from backend.core.tree_operations import calculate_size, collect_files, dfs, find_by_name


def test_tree_operations_and_recursive_size() -> None:
    file_system = FileSystem()
    documents = file_system.add_folder("root", "Documents")
    projects = file_system.add_folder(documents.id, "Projects")
    first_file = file_system.add_file(projects.id, "one.py", 10)
    second_file = file_system.add_file(documents.id, "two.py", 20)

    assert calculate_size(file_system.get_root()) == 30
    assert [node.name for node in collect_files(file_system.get_root())] == ["one.py", "two.py"]
    assert find_by_name(file_system.get_root(), "Projects") == [projects]
    assert [node.name for node in dfs(file_system.get_root())] == ["C:", "Documents", "Projects", "one.py", "two.py"]
    assert first_file.parent is projects
    assert second_file.parent is documents


def test_delete_and_move_update_relationships_and_sizes() -> None:
    file_system = FileSystem()
    source = file_system.add_folder("root", "Source")
    target = file_system.add_folder("root", "Target")
    file_node = file_system.add_file(source.id, "data.bin", 42)

    file_system.move_node(file_node.id, target.id)
    assert file_node.parent is target
    assert calculate_size(source) == 0
    assert calculate_size(target) == 42
    file_system.delete_node(file_node.id)
    assert calculate_size(target) == 0


def test_invalid_operations_are_rejected_without_partial_changes() -> None:
    file_system = FileSystem()
    folder = file_system.add_folder("root", "Folder")
    child = file_system.add_folder(folder.id, "Child")
    file_system.add_file(folder.id, "same.txt", 1)

    with pytest.raises(DuplicateNameError):
        file_system.add_file(folder.id, "same.txt", 2)
    with pytest.raises(InvalidOperationError):
        file_system.move_node(folder.id, child.id)
    with pytest.raises(InvalidOperationError):
        file_system.delete_node("root")
    with pytest.raises(NodeNotFoundError):
        file_system.find_node("missing")
    assert [node.name for node in folder.children] == ["Child", "same.txt"]
