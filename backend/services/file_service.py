"""Service layer bridging FastAPI routes with Core (Member 1) and Algorithms (Member 3).

This module strictly follows the contracts defined in AGENTS.md without assuming
unfinalized internal signatures of Member 1 or Member 3 modules.
"""

from __future__ import annotations

import importlib
from typing import Any, Callable, Protocol


# ---------------------------------------------------------------------------
# Service-level exceptions (mapped to consistent HTTP status codes in API)
# ---------------------------------------------------------------------------


class ServiceError(Exception):
    """Base exception for service layer errors."""

    def __init__(self, message: str, error_code: str = "service_error") -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code


class NodeNotFoundError(ServiceError):
    """Raised when a requested node, parent, or target folder does not exist (404)."""

    def __init__(self, message: str = "Node not found.") -> None:
        super().__init__(message, error_code="node_not_found")


class DuplicateNameError(ServiceError):
    """Raised when a sibling with the same name already exists in a folder (409)."""

    def __init__(self, message: str = "An item with this name already exists in the folder.") -> None:
        super().__init__(message, error_code="duplicate_name")


class InvalidOperationError(ServiceError):
    """Raised when an operation violates file system business rules (400)."""

    def __init__(self, message: str = "Invalid file system operation.") -> None:
        super().__init__(message, error_code="invalid_operation")


class ValidationServiceError(ServiceError):
    """Raised when input values fail domain validation (422)."""

    def __init__(self, message: str = "Validation failed.") -> None:
        super().__init__(message, error_code="validation_error")


class IntegrationNotReadyError(ServiceError):
    """Raised when Member 1 or Member 3 modules are not yet integrated (503)."""

    def __init__(self, message: str) -> None:
        super().__init__(message, error_code="integration_not_ready")


# ---------------------------------------------------------------------------
# Contracts defined in AGENTS.md (Protocols for clarity and testability)
# ---------------------------------------------------------------------------


class NodeProtocol(Protocol):
    """Expected Node attributes from AGENTS.md Section 3.1."""

    id: Any
    name: str
    type: str
    size: int
    parent: Any
    children: list[Any]


class FileSystemProtocol(Protocol):
    """Expected FileSystem methods from AGENTS.md Section 3.2."""

    def add_folder(self, parent_id: Any, name: str) -> Any: ...
    def add_file(self, parent_id: Any, name: str, size: int) -> Any: ...
    def delete_node(self, node_id: Any) -> Any: ...
    def move_node(self, node_id: Any, target_id: Any) -> Any: ...
    def find_node(self, node_id: Any) -> Any: ...
    def get_root(self) -> Any: ...


# ---------------------------------------------------------------------------
# FileService
# ---------------------------------------------------------------------------


class FileService:
    """Coordinates virtual file system operations and disk analysis.

    Integration points with Member 1 and Member 3:
    - Member 1 (`backend/core/file_system.py`): `FileSystem` class with methods
      `add_folder`, `add_file`, `delete_node`, `move_node`, `find_node`, `get_root`.
    - Member 1 (`backend/core/tree_operations.py`): `calculate_size(node)` function.
    - Member 3 (`backend/algorithms/path_utils.py`): path builder function
      (exact function name/signature is not fixed in AGENTS.md; passed via
      `path_resolver` or configured once Member 3 finalizes `path_utils.py`).
    - Member 3 (`backend/algorithms/disk_analyzer.py`): analysis functions/class
      (exact function names/return dicts are not fixed in AGENTS.md; passed via
      `largest_files_fn`, `statistics_fn`, `folders_fn` or configured once
      Member 3 finalizes `disk_analyzer.py`).
    """

    def __init__(
        self,
        file_system: FileSystemProtocol | None = None,
        calculate_size_fn: Callable[[Any], int] | None = None,
        path_resolver_fn: Callable[[Any], str] | None = None,
        largest_files_fn: Callable[[Any, int], list[dict[str, Any]]] | None = None,
        statistics_fn: Callable[[Any], dict[str, Any]] | None = None,
        folders_fn: Callable[[Any], list[dict[str, Any]]] | None = None,
    ) -> None:
        self._file_system = file_system
        self._calculate_size_fn = calculate_size_fn
        self._path_resolver_fn = path_resolver_fn
        self._largest_files_fn = largest_files_fn
        self._statistics_fn = statistics_fn
        self._folders_fn = folders_fn

        if self._file_system is None or self._calculate_size_fn is None:
            self._try_bind_core_modules()

        if (
            self._path_resolver_fn is None
            or self._largest_files_fn is None
            or self._statistics_fn is None
            or self._folders_fn is None
        ):
            self._try_bind_algorithm_modules()

    def _try_bind_core_modules(self) -> None:
        """Bind Member 1 core modules if they exist and match AGENTS.md contracts."""
        if self._file_system is None:
            try:
                fs_module = importlib.import_module("backend.core.file_system")
                fs_cls = getattr(fs_module, "FileSystem", None)
                if fs_cls is not None:
                    self._file_system = fs_cls()
            except ImportError:
                pass

        if self._calculate_size_fn is None:
            try:
                ops_module = importlib.import_module("backend.core.tree_operations")
                calc_fn = getattr(ops_module, "calculate_size", None)
                if callable(calc_fn):
                    self._calculate_size_fn = calc_fn
            except ImportError:
                pass

    def _try_bind_algorithm_modules(self) -> None:
        """Bind Member 3 algorithm modules using Member 1's DFS traversal."""
        try:
            path_module = importlib.import_module("backend.algorithms.path_utils")
            get_full_path = getattr(path_module, "get_full_path", None)
        except ImportError:
            get_full_path = None

        if self._path_resolver_fn is None and callable(get_full_path):
            self._path_resolver_fn = get_full_path

        try:
            ops_module = importlib.import_module("backend.core.tree_operations")
            dfs_fn = getattr(ops_module, "dfs", None)
            core_calc_fn = getattr(ops_module, "calculate_size", None)
            analyzer_module = importlib.import_module("backend.algorithms.disk_analyzer")
            largest_fn = getattr(analyzer_module, "find_largest_files", None)
            stats_fn = getattr(analyzer_module, "calculate_disk_statistics", None)
            folders_fn = getattr(analyzer_module, "get_folder_sizes", None)
        except ImportError:
            return

        path_fn = self._path_resolver_fn or get_full_path
        calc_fn = self._calculate_size_fn or core_calc_fn

        if self._largest_files_fn is None and callable(dfs_fn) and callable(largest_fn) and callable(path_fn):
            def _largest_files_adapter(root: Any, n: int) -> list[dict[str, Any]]:
                nodes = largest_fn(dfs_fn(root), n)
                return [
                    {
                        "id": str(getattr(node, "id")),
                        "name": str(getattr(node, "name")),
                        "size": int(getattr(node, "size", 0)),
                        "path": str(path_fn(node)),
                    }
                    for node in nodes
                ]

            self._largest_files_fn = _largest_files_adapter

        if self._statistics_fn is None and callable(dfs_fn) and callable(stats_fn):
            self._statistics_fn = lambda root: stats_fn(dfs_fn(root))

        if (
            self._folders_fn is None
            and callable(dfs_fn)
            and callable(folders_fn)
            and callable(calc_fn)
            and callable(path_fn)
        ):
            def _folders_adapter(root: Any) -> list[dict[str, Any]]:
                folder_pairs = folders_fn(dfs_fn(root), calc_fn)
                return [
                    {
                        "id": str(getattr(folder, "id")),
                        "name": str(getattr(folder, "name")),
                        "path": str(path_fn(folder)),
                        "size": int(size),
                    }
                    for folder, size in folder_pairs
                ]

            self._folders_fn = _folders_adapter

    def _require_file_system(self) -> FileSystemProtocol:
        if self._file_system is None:
            raise IntegrationNotReadyError(
                "Core FileSystem module (Member 1: backend/core/file_system.py) "
                "is not integrated yet."
            )
        return self._file_system

    def _require_calculate_size(self) -> Callable[[Any], int]:
        if self._calculate_size_fn is None:
            raise IntegrationNotReadyError(
                "Tree size calculation function (Member 1: calculate_size in "
                "backend/core/tree_operations.py) is not integrated yet."
            )
        return self._calculate_size_fn

    def _find_node_or_raise(self, node_id: Any) -> Any:
        """Look up a node via FileSystem.find_node and raise 404 if missing."""
        fs = self._require_file_system()
        node = self._call_core(fs.find_node, node_id)
        if node is None:
            raise NodeNotFoundError(f"Node with id '{node_id}' was not found.")
        return node

    def _call_core(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        """Invoke a core/algorithm function and translate domain errors cleanly."""
        try:
            fs_module = importlib.import_module("backend.core.file_system")
            core_not_found = getattr(fs_module, "NodeNotFoundError", ())
            core_duplicate = getattr(fs_module, "DuplicateNameError", ())
            core_invalid = getattr(fs_module, "InvalidOperationError", ())
            core_base = getattr(fs_module, "FileSystemError", ())
        except ImportError:
            core_not_found = ()
            core_duplicate = ()
            core_invalid = ()
            core_base = ()

        try:
            return fn(*args, **kwargs)
        except ServiceError:
            raise
        except core_not_found as exc:
            raise NodeNotFoundError(str(exc) or "Requested node not found.") from exc
        except core_duplicate as exc:
            raise DuplicateNameError(str(exc) or "An item with this name already exists.") from exc
        except core_invalid as exc:
            raise InvalidOperationError(str(exc) or "Invalid file system operation.") from exc
        except core_base as exc:
            raise InvalidOperationError(str(exc) or "File system error.") from exc
        except KeyError as exc:
            raise NodeNotFoundError(str(exc) or "Requested node not found.") from exc
        except LookupError as exc:
            raise NodeNotFoundError(str(exc) or "Requested resource not found.") from exc
        except ValueError as exc:
            msg = str(exc)
            lowered = msg.lower()
            if "duplicate" in lowered or "already exists" in lowered or "same name" in lowered:
                raise DuplicateNameError(msg) from exc
            if "not found" in lowered or "does not exist" in lowered or "invalid node" in lowered or "invalid parent" in lowered or "invalid target" in lowered:
                raise NodeNotFoundError(msg) from exc
            if "negative" in lowered:
                raise ValidationServiceError(msg) from exc
            raise InvalidOperationError(msg or "Invalid operation.") from exc

    def _node_to_dict(self, node: Any, include_children: bool = False) -> dict[str, Any]:
        """Convert a Node object into a JSON-serializable dictionary."""
        parent = getattr(node, "parent", None)
        node_type = getattr(node, "type", "")
        raw_size = int(getattr(node, "size", 0))

        # Folder sizes must reflect the current tree state dynamically (AGENTS.md 3.1 & 3.3).
        if node_type == "folder" and self._calculate_size_fn is not None:
            computed_size = int(self._call_core(self._calculate_size_fn, node))
        else:
            computed_size = raw_size

        data: dict[str, Any] = {
            "id": str(getattr(node, "id")),
            "name": str(getattr(node, "name")),
            "type": str(node_type),
            "size": computed_size,
            "parent_id": str(parent.id) if parent is not None else None,
        }

        if include_children:
            children = getattr(node, "children", []) or []
            data["children"] = [
                self._node_to_dict(child, include_children=True) for child in children
            ]

        return data

    # ------------------------------------------------------------------
    # Tree & Node Operations (AGENTS.md Section 3.2 & Section 7)
    # ------------------------------------------------------------------

    def get_tree(self) -> dict[str, Any]:
        """Return the complete hierarchical tree starting from root."""
        fs = self._require_file_system()
        root = self._call_core(fs.get_root)
        if root is None:
            raise NodeNotFoundError("Root node does not exist.")
        return self._node_to_dict(root, include_children=True)

    def create_folder(self, parent_id: Any, name: str) -> dict[str, Any]:
        """Create a new folder under parent_id."""
        cleaned_name = name.strip()
        if not cleaned_name:
            raise ValidationServiceError("Folder name cannot be empty.")

        fs = self._require_file_system()
        parent = self._find_node_or_raise(parent_id)
        if getattr(parent, "type", None) != "folder":
            raise InvalidOperationError("Files cannot contain folders.")

        created = self._call_core(fs.add_folder, parent.id, cleaned_name)
        if created is None:
            raise InvalidOperationError("Folder creation did not return a node.")
        return self._node_to_dict(created, include_children=False)

    def create_file(self, parent_id: Any, name: str, size: int) -> dict[str, Any]:
        """Create a new file under parent_id with non-negative byte size."""
        cleaned_name = name.strip()
        if not cleaned_name:
            raise ValidationServiceError("File name cannot be empty.")
        if size < 0:
            raise ValidationServiceError("File size cannot be negative.")

        fs = self._require_file_system()
        parent = self._find_node_or_raise(parent_id)
        if getattr(parent, "type", None) != "folder":
            raise InvalidOperationError("Files cannot contain other files.")

        created = self._call_core(fs.add_file, parent.id, cleaned_name, size)
        if created is None:
            raise InvalidOperationError("File creation did not return a node.")
        return self._node_to_dict(created, include_children=False)

    def delete_node(self, node_id: Any) -> dict[str, Any]:
        """Delete a file or folder (and its subtree)."""
        fs = self._require_file_system()
        node = self._find_node_or_raise(node_id)
        root = self._call_core(fs.get_root)
        if root is not None and getattr(node, "id") == getattr(root, "id"):
            raise InvalidOperationError("The root directory cannot be deleted.")

        self._call_core(fs.delete_node, node.id)
        return {
            "message": f"'{node.name}' deleted successfully.",
            "deleted_id": str(node.id),
        }

    def move_node(self, node_id: Any, target_id: Any) -> dict[str, Any]:
        """Move a file or folder into target_id."""
        fs = self._require_file_system()
        node = self._find_node_or_raise(node_id)
        target = self._find_node_or_raise(target_id)
        root = self._call_core(fs.get_root)

        if root is not None and getattr(node, "id") == getattr(root, "id"):
            raise InvalidOperationError("The root directory cannot be moved.")
        if getattr(target, "type", None) != "folder":
            raise InvalidOperationError("Destination must be a folder.")
        if getattr(node, "id") == getattr(target, "id"):
            raise InvalidOperationError("A folder cannot be moved into itself.")

        moved = self._call_core(fs.move_node, node.id, target.id)
        result_node = moved if moved is not None else self._find_node_or_raise(node.id)
        return self._node_to_dict(result_node, include_children=False)

    def get_node_size(self, node_id: Any) -> dict[str, Any]:
        """Calculate the recursive size of a node using Member 1's calculate_size."""
        calc_fn = self._require_calculate_size()
        node = self._find_node_or_raise(node_id)
        total_size = int(self._call_core(calc_fn, node))
        return {
            "id": str(node.id),
            "name": str(node.name),
            "type": str(node.type),
            "size": total_size,
        }

    # ------------------------------------------------------------------
    # Path & Disk Analysis Operations (Member 3 integration boundary)
    # ------------------------------------------------------------------

    def get_node_path(self, node_id: Any) -> dict[str, Any]:
        """Get the full virtual path of a node using Member 3's path utility."""
        if self._path_resolver_fn is None:
            raise IntegrationNotReadyError(
                "Path utility (Member 3: backend/algorithms/path_utils.py) "
                "is not integrated yet. Exact function signature must be confirmed."
            )
        node = self._find_node_or_raise(node_id)
        path = str(self._call_core(self._path_resolver_fn, node))
        return {
            "id": str(node.id),
            "path": path,
        }

    def get_largest_files(self, n: int = 5) -> dict[str, Any]:
        """Return the largest N files using Member 3's Min-Heap analyzer."""
        if n <= 0:
            raise ValidationServiceError("Parameter 'n' must be greater than zero.")
        if self._largest_files_fn is None:
            raise IntegrationNotReadyError(
                "Largest-files analyzer (Member 3: backend/algorithms/disk_analyzer.py) "
                "is not integrated yet. Exact function signature must be confirmed."
            )

        fs = self._require_file_system()
        root = self._call_core(fs.get_root)
        files = self._call_core(self._largest_files_fn, root, n)
        return {
            "n": n,
            "files": files,
        }

    def get_statistics(self) -> dict[str, Any]:
        """Return overall disk statistics using Member 3's disk analyzer."""
        if self._statistics_fn is None:
            raise IntegrationNotReadyError(
                "Disk statistics analyzer (Member 3: backend/algorithms/disk_analyzer.py) "
                "is not integrated yet. Exact function signature must be confirmed."
            )

        fs = self._require_file_system()
        root = self._call_core(fs.get_root)
        stats = self._call_core(self._statistics_fn, root)
        return stats

    def get_folder_sizes(self) -> dict[str, Any]:
        """Return size breakdown for folders using Member 3's disk analyzer."""
        if self._folders_fn is None:
            raise IntegrationNotReadyError(
                "Folder size analyzer (Member 3: backend/algorithms/disk_analyzer.py) "
                "is not integrated yet. Exact function signature must be confirmed."
            )

        fs = self._require_file_system()
        root = self._call_core(fs.get_root)
        folders = self._call_core(self._folders_fn, root)
        return {
            "folders": folders,
        }
