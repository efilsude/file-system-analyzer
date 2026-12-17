"""Tree node model for the virtual file system."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Node:
    """A file or folder in the virtual file-system tree."""

    id: str
    name: str
    type: str
    size: int = 0
    parent: Node | None = field(default=None, repr=False)
    children: list[Node] = field(default_factory=list, repr=False)

    def __post_init__(self) -> None:
        if self.type not in {"file", "folder"}:
            raise ValueError("Node type must be 'file' or 'folder'.")
        if not self.name or not self.name.strip():
            raise ValueError("Node name cannot be empty.")
        if not isinstance(self.size, int) or isinstance(self.size, bool) or self.size < 0:
            raise ValueError("File size must be a non-negative integer.")
        if self.type == "file" and self.children:
            raise ValueError("Files cannot have children.")

    @property
    def is_file(self) -> bool:
        return self.type == "file"

    @property
    def is_folder(self) -> bool:
        return self.type == "folder"

    def to_dict(self, include_children: bool = True) -> dict[str, Any]:
        """Return a JSON-serializable representation of this node."""
        result: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "size": self.size,
        }
        if include_children:
            result["children"] = [child.to_dict() for child in self.children]
        return result
