import pytest

from backend.core.node import Node


def test_node_models_file_and_folder() -> None:
    folder = Node("folder", "Documents", "folder")
    file_node = Node("file", "notes.txt", "file", size=12, parent=folder)
    folder.children.append(file_node)

    assert folder.is_folder
    assert file_node.is_file
    assert folder.to_dict()["children"][0]["size"] == 12


@pytest.mark.parametrize("node_type", ["unknown", "directory"])
def test_invalid_node_type_is_rejected(node_type: str) -> None:
    with pytest.raises(ValueError):
        Node("id", "name", node_type)


def test_negative_size_is_rejected() -> None:
    with pytest.raises(ValueError):
        Node("id", "file.txt", "file", size=-1)
