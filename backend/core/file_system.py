"""Virtual file-system tree and mutation operations."""

from __future__ import annotations

from .node import Node


class FileSystemError(Exception):
    """Base exception for invalid virtual file-system operations."""


class NodeNotFoundError(FileSystemError):
    """Raised when a node ID does not exist."""


class DuplicateNameError(FileSystemError):
    """Raised when a sibling with the same name already exists."""


class InvalidOperationError(FileSystemError):
    """Raised when an operation violates tree business rules."""


class FileSystem:
    """Own and modify a virtual file-system represented by a general tree."""

    def __init__(self, root_name: str = "C:") -> None:
        self._next_id = 1
        self.root = Node(id="root", name=root_name, type="folder")

    def get_root(self) -> Node:
        return self.root

    def find_node(self, node_id: str) -> Node:
        if node_id == self.root.id:
            return self.root
        return self._find_in_subtree(self.root, node_id) or self._raise_not_found(node_id)

    def add_folder(self, parent_id: str, name: str) -> Node:
        parent = self._get_folder(parent_id)
        self._ensure_unique_name(parent, name)
        folder = Node(id=self._new_id(), name=name, type="folder", parent=parent)
        parent.children.append(folder)
        return folder

    def add_file(self, parent_id: str, name: str, size: int) -> Node:
        parent = self._get_folder(parent_id)
        self._ensure_unique_name(parent, name)
        file_node = Node(id=self._new_id(), name=name, type="file", size=size, parent=parent)
        parent.children.append(file_node)
        return file_node

    def delete_node(self, node_id: str) -> None:
        node = self.find_node(node_id)
        if node is self.root:
            raise InvalidOperationError("The root directory cannot be deleted.")
        assert node.parent is not None
        node.parent.children.remove(node)
        node.parent = None

    def move_node(self, node_id: str, target_id: str) -> Node:
        node = self.find_node(node_id)
        target = self._get_folder(target_id)
        if node is self.root:
            raise InvalidOperationError("The root directory cannot be moved.")
        if node is target or self._contains(node, target):
            raise InvalidOperationError("A folder cannot be moved into itself or its descendants.")
        self._ensure_unique_name(target, node.name, excluded=node)
        assert node.parent is not None
        node.parent.children.remove(node)
        target.children.append(node)
        node.parent = target
        return node

    def _new_id(self) -> str:
        node_id = f"node-{self._next_id}"
        self._next_id += 1
        return node_id

    def _get_folder(self, node_id: str) -> Node:
        node = self.find_node(node_id)
        if not node.is_folder:
            raise InvalidOperationError("The destination must be a folder.")
        return node

    @staticmethod
    def _ensure_unique_name(parent: Node, name: str, excluded: Node | None = None) -> None:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Node name cannot be empty.")
        if any(child is not excluded and child.name == name for child in parent.children):
            raise DuplicateNameError(f"A node named '{name}' already exists in this folder.")

    @staticmethod
    def _contains(ancestor: Node, candidate: Node) -> bool:
        return any(child is candidate or FileSystem._contains(child, candidate) for child in ancestor.children)

    @staticmethod
    def _find_in_subtree(node: Node, node_id: str) -> Node | None:
        for child in node.children:
            if child.id == node_id:
                return child
            found = FileSystem._find_in_subtree(child, node_id)
            if found is not None:
                return found
        return None

    @staticmethod
    def _raise_not_found(node_id: str) -> Node:
        raise NodeNotFoundError(f"Node '{node_id}' was not found.")
