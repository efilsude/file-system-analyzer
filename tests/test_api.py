"""Mocked unit tests for Member 2 (API, Service, and Static Routing).

NOTE: These tests use an in-memory mock FileSystem and mock algorithm callbacks
because Member 1 (backend/core/) and Member 3 (backend/algorithms/) modules are
not yet present in this branch. They verify API contracts, validation, error
status codes, and static serving -- NOT real integration with Core/Algorithms.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.services.file_service import FileService


@dataclass
class MockNode:
    id: str
    name: str
    type: str
    size: int = 0
    parent: MockNode | None = None
    children: list[MockNode] = field(default_factory=list)


class MockFileSystem:
    """Minimal mock implementing AGENTS.md Section 3.2 FileSystem contract."""

    def __init__(self) -> None:
        self.root = MockNode(id="root", name="C:", type="folder", size=0)
        self._counter = 0

    def _next_id(self) -> str:
        self._counter += 1
        return f"node-{self._counter}"

    def get_root(self) -> MockNode:
        return self.root

    def find_node(self, node_id: Any) -> MockNode | None:
        stack = [self.root]
        while stack:
            current = stack.pop()
            if current.id == str(node_id):
                return current
            stack.extend(current.children)
        return None

    def _ensure_unique_name(self, parent: MockNode, name: str) -> None:
        for child in parent.children:
            if child.name == name:
                raise ValueError(f"Duplicate name '{name}' in folder '{parent.name}'.")

    def add_folder(self, parent_id: Any, name: str) -> MockNode:
        parent = self.find_node(parent_id)
        if parent is None:
            raise KeyError(f"Parent '{parent_id}' not found.")
        if parent.type != "folder":
            raise ValueError("Files cannot contain folders.")
        self._ensure_unique_name(parent, name)
        folder = MockNode(id=self._next_id(), name=name, type="folder", size=0, parent=parent)
        parent.children.append(folder)
        return folder

    def add_file(self, parent_id: Any, name: str, size: int) -> MockNode:
        parent = self.find_node(parent_id)
        if parent is None:
            raise KeyError(f"Parent '{parent_id}' not found.")
        if parent.type != "folder":
            raise ValueError("Files cannot contain files.")
        if size < 0:
            raise ValueError("File size cannot be negative.")
        self._ensure_unique_name(parent, name)
        file_node = MockNode(id=self._next_id(), name=name, type="file", size=size, parent=parent)
        parent.children.append(file_node)
        return file_node

    def delete_node(self, node_id: Any) -> None:
        node = self.find_node(node_id)
        if node is None:
            raise KeyError(f"Node '{node_id}' not found.")
        if node is self.root:
            raise ValueError("Cannot delete root.")
        assert node.parent is not None
        node.parent.children = [c for c in node.parent.children if c.id != node.id]
        node.parent = None

    def move_node(self, node_id: Any, target_id: Any) -> MockNode:
        node = self.find_node(node_id)
        target = self.find_node(target_id)
        if node is None or target is None:
            raise KeyError("Source or target node not found.")
        if node is self.root:
            raise ValueError("Cannot move root.")
        if target.type != "folder":
            raise ValueError("Target must be a folder.")
        cursor: MockNode | None = target
        while cursor is not None:
            if cursor is node:
                raise ValueError("Cannot move a folder into itself or its descendant.")
            cursor = cursor.parent
        self._ensure_unique_name(target, node.name)
        assert node.parent is not None
        node.parent.children = [c for c in node.parent.children if c.id != node.id]
        node.parent = target
        target.children.append(node)
        return node


def mock_calculate_size(node: MockNode) -> int:
    if node.type == "file":
        return node.size
    return sum(mock_calculate_size(child) for child in node.children)


def mock_path_resolver(node: MockNode) -> str:
    parts: list[str] = []
    current: MockNode | None = node
    while current is not None:
        parts.append(current.name)
        current = current.parent
    return "/".join(reversed(parts))


def mock_largest_files(root: MockNode, n: int) -> list[dict[str, Any]]:
    files: list[dict[str, Any]] = []
    stack = [root]
    while stack:
        curr = stack.pop()
        if curr.type == "file":
            files.append({
                "id": curr.id,
                "name": curr.name,
                "size": curr.size,
                "path": mock_path_resolver(curr),
            })
        stack.extend(curr.children)
    files.sort(key=lambda item: item["size"], reverse=True)
    return files[:n]


def mock_statistics(root: MockNode) -> dict[str, Any]:
    file_count = 0
    folder_count = 0
    stack = [root]
    while stack:
        curr = stack.pop()
        if curr.type == "file":
            file_count += 1
        else:
            folder_count += 1
            stack.extend(curr.children)
    return {
        "total_size": mock_calculate_size(root),
        "file_count": file_count,
        "folder_count": folder_count,
    }


def mock_folder_sizes(root: MockNode) -> list[dict[str, Any]]:
    folders: list[dict[str, Any]] = []
    stack = [root]
    while stack:
        curr = stack.pop()
        if curr.type == "folder":
            folders.append({
                "id": curr.id,
                "name": curr.name,
                "path": mock_path_resolver(curr),
                "size": mock_calculate_size(curr),
            })
            stack.extend(curr.children)
    return folders


@pytest.fixture()
def client() -> TestClient:
    fs = MockFileSystem()
    service = FileService(
        file_system=fs,
        calculate_size_fn=mock_calculate_size,
        path_resolver_fn=mock_path_resolver,
        largest_files_fn=mock_largest_files,
        statistics_fn=mock_statistics,
        folders_fn=mock_folder_sizes,
    )
    app = create_app(file_service=service)
    return TestClient(app, raise_server_exceptions=False)


def test_static_frontend_and_api_do_not_conflict(client: TestClient) -> None:
    index_res = client.get("/")
    assert index_res.status_code == 200
    assert "File System Explorer" in index_res.text

    css_res = client.get("/css/style.css")
    assert css_res.status_code == 200

    js_res = client.get("/js/api.js")
    assert js_res.status_code == 200

    unknown_api = client.get("/api/does-not-exist")
    assert unknown_api.status_code == 404
    assert unknown_api.json()["detail"] == "Not Found"


def test_unintegrated_service_returns_503_gracefully(monkeypatch: pytest.MonkeyPatch) -> None:
    def _raise_import_error(_name: str) -> Any:
        raise ImportError("Simulated missing module")

    monkeypatch.setattr("backend.services.file_service.importlib.import_module", _raise_import_error)
    service = FileService()
    app = create_app(file_service=service, seed_demo=False)
    unlinked_client = TestClient(app)

    res = unlinked_client.get("/api/tree")
    assert res.status_code == 503
    body = res.json()
    assert body["error_code"] == "integration_not_ready"


def test_tree_and_crud_happy_path(client: TestClient) -> None:
    tree_res = client.get("/api/tree")
    assert tree_res.status_code == 200
    assert tree_res.json()["name"] == "C:"

    folder_res = client.post("/api/folders", json={"parent_id": "root", "name": "Docs"})
    assert folder_res.status_code == 201
    docs_id = folder_res.json()["id"]

    file_res = client.post(
        "/api/files",
        json={"parent_id": docs_id, "name": "notes.txt", "size": 512},
    )
    assert file_res.status_code == 201
    file_id = file_res.json()["id"]

    size_res = client.get(f"/api/nodes/{docs_id}/size")
    assert size_res.status_code == 200
    assert size_res.json()["size"] == 512

    path_res = client.get(f"/api/nodes/{file_id}/path")
    assert path_res.status_code == 200
    assert path_res.json()["path"] == "C:/Docs/notes.txt"


def test_validation_422_and_business_errors_404_409_400(client: TestClient) -> None:
    # 422 on negative file size & empty name
    neg_res = client.post("/api/files", json={"parent_id": "root", "name": "a.txt", "size": -5})
    assert neg_res.status_code == 422
    assert neg_res.json()["error_code"] == "validation_error"

    empty_res = client.post("/api/folders", json={"parent_id": "root", "name": "   "})
    assert empty_res.status_code == 422

    # 404 on unknown parent
    missing_parent = client.post("/api/folders", json={"parent_id": "missing", "name": "X"})
    assert missing_parent.status_code == 404
    assert missing_parent.json()["error_code"] == "node_not_found"

    # Create folder and check 409 on duplicate name
    docs = client.post("/api/folders", json={"parent_id": "root", "name": "Docs"}).json()
    dup_res = client.post("/api/folders", json={"parent_id": "root", "name": "Docs"})
    assert dup_res.status_code == 409
    assert dup_res.json()["error_code"] == "duplicate_name"

    # Create file and check 400 when adding under a file
    f = client.post("/api/files", json={"parent_id": docs["id"], "name": "a.bin", "size": 10}).json()
    under_file = client.post("/api/folders", json={"parent_id": f["id"], "name": "Sub"})
    assert under_file.status_code == 400
    assert under_file.json()["error_code"] == "invalid_operation"

    # 400 when deleting or moving root
    del_root = client.delete("/api/nodes/root")
    assert del_root.status_code == 400

    move_root = client.put("/api/nodes/root/move", json={"target_id": docs["id"]})
    assert move_root.status_code == 400

    # 400 when moving folder into itself or descendant
    sub = client.post("/api/folders", json={"parent_id": docs["id"], "name": "Sub"}).json()
    move_self = client.put(f"/api/nodes/{docs['id']}/move", json={"target_id": docs["id"]})
    assert move_self.status_code == 400

    move_desc = client.put(f"/api/nodes/{docs['id']}/move", json={"target_id": sub["id"]})
    assert move_desc.status_code == 400


def test_move_delete_and_analysis_endpoints(client: TestClient) -> None:
    folder_a = client.post("/api/folders", json={"parent_id": "root", "name": "A"}).json()
    folder_b = client.post("/api/folders", json={"parent_id": "root", "name": "B"}).json()
    file_1 = client.post(
        "/api/files", json={"parent_id": folder_a["id"], "name": "big.iso", "size": 5000}
    ).json()
    client.post("/api/files", json={"parent_id": folder_b["id"], "name": "small.txt", "size": 100})

    # Move file_1 from A to B
    move_res = client.put(f"/api/nodes/{file_1['id']}/move", json={"target_id": folder_b["id"]})
    assert move_res.status_code == 200
    assert move_res.json()["parent_id"] == folder_b["id"]

    # Analysis endpoints
    largest_res = client.get("/api/analysis/largest-files?n=1")
    assert largest_res.status_code == 200
    assert len(largest_res.json()["files"]) == 1
    assert largest_res.json()["files"][0]["name"] == "big.iso"

    bad_n = client.get("/api/analysis/largest-files?n=0")
    assert bad_n.status_code == 422

    stats_res = client.get("/api/analysis/statistics")
    assert stats_res.status_code == 200
    assert stats_res.json() == {"total_size": 5100, "file_count": 2, "folder_count": 3}

    folders_res = client.get("/api/analysis/folders")
    assert folders_res.status_code == 200
    assert len(folders_res.json()["folders"]) == 3

    # Delete folder B (and its children)
    del_res = client.delete(f"/api/nodes/{folder_b['id']}")
    assert del_res.status_code == 200
    assert client.get(f"/api/nodes/{file_1['id']}/size").status_code == 404


def test_unexpected_exception_returns_controlled_500() -> None:
    class BrokenFS(MockFileSystem):
        def get_root(self) -> MockNode:
            raise RuntimeError("Unexpected crash details")

    app = create_app(file_service=FileService(file_system=BrokenFS()))
    client = TestClient(app, raise_server_exceptions=False)

    res = client.get("/api/tree")
    assert res.status_code == 500
    body = res.json()
    assert body["error_code"] == "internal_server_error"
    assert "Unexpected crash details" not in body["detail"]


def test_real_integration_crud_algorithms_and_paths(integration_client: TestClient) -> None:
    docs = integration_client.post("/api/folders", json={"parent_id": "root", "name": "Docs"}).json()
    sub = integration_client.post("/api/folders", json={"parent_id": docs["id"], "name": "Work"}).json()
    f1 = integration_client.post(
        "/api/files", json={"parent_id": docs["id"], "name": "small.txt", "size": 250}
    ).json()
    f2 = integration_client.post(
        "/api/files", json={"parent_id": sub["id"], "name": "large.bin", "size": 4096}
    ).json()

    # Path and recursive size
    path_res = integration_client.get(f"/api/nodes/{f2['id']}/path")
    assert path_res.status_code == 200
    assert path_res.json()["path"] == "C:/Docs/Work/large.bin"

    size_res = integration_client.get(f"/api/nodes/{docs['id']}/size")
    assert size_res.status_code == 200
    assert size_res.json()["size"] == 4346

    # Largest files via real MinHeap + DFS
    largest_res = integration_client.get("/api/analysis/largest-files?n=2")
    assert largest_res.status_code == 200
    files = largest_res.json()["files"]
    assert [item["name"] for item in files] == ["large.bin", "small.txt"]
    assert files[0]["path"] == "C:/Docs/Work/large.bin"

    # Statistics via real DFS
    stats_res = integration_client.get("/api/analysis/statistics")
    assert stats_res.status_code == 200
    assert stats_res.json() == {
        "total_size": 4346,
        "file_count": 2,
        "folder_count": 3,
    }

    # Folder sizes via real DFS + calculate_size
    folders_res = integration_client.get("/api/analysis/folders")
    assert folders_res.status_code == 200
    folder_map = {item["path"]: item["size"] for item in folders_res.json()["folders"]}
    assert folder_map["C:/"] == 4346
    assert folder_map["C:/Docs"] == 4346
    assert folder_map["C:/Docs/Work"] == 4096

    # Move updates paths dynamically
    move_res = integration_client.put(f"/api/nodes/{f1['id']}/move", json={"target_id": sub["id"]})
    assert move_res.status_code == 200
    moved_path = integration_client.get(f"/api/nodes/{f1['id']}/path")
    assert moved_path.json()["path"] == "C:/Docs/Work/small.txt"


def test_real_integration_core_exception_mapping(integration_client: TestClient) -> None:
    # 404 from Core NodeNotFoundError
    not_found = integration_client.get("/api/nodes/nonexistent/size")
    assert not_found.status_code == 404
    assert not_found.json()["error_code"] == "node_not_found"

    # 409 from Core DuplicateNameError
    docs = integration_client.post("/api/folders", json={"parent_id": "root", "name": "Docs"}).json()
    dup = integration_client.post("/api/folders", json={"parent_id": "root", "name": "Docs"})
    assert dup.status_code == 409
    assert dup.json()["error_code"] == "duplicate_name"

    # 400 from Core InvalidOperationError (move into self / delete root)
    move_self = integration_client.put(f"/api/nodes/{docs['id']}/move", json={"target_id": docs["id"]})
    assert move_self.status_code == 400
    assert move_self.json()["error_code"] == "invalid_operation"

    del_root = integration_client.delete("/api/nodes/root")
    assert del_root.status_code == 400
    assert del_root.json()["error_code"] == "invalid_operation"


def test_startup_demo_data_is_seeded_once() -> None:
    from backend.main import seed_demo_data

    app = create_app(seed_demo=True)
    demo_client = TestClient(app)

    stats = demo_client.get("/api/analysis/statistics").json()
    assert stats == {
        "total_size": 55_709_600,
        "file_count": 5,
        "folder_count": 5,
    }

    largest = demo_client.get("/api/analysis/largest-files?n=1").json()["files"]
    assert largest[0]["name"] == "big.bin"
    assert largest[0]["path"] == "C:/Projects/data/big.bin"

    # Calling seed_demo_data again must not duplicate existing folders
    seed_demo_data(app.state.file_service._file_system)
    stats_after = demo_client.get("/api/analysis/statistics").json()
    assert stats_after == stats
