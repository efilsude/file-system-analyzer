"""FastAPI route definitions matching AGENTS.md Section 7."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, status

from backend.api.schemas import (
    DeleteNodeResponse,
    FileCreateRequest,
    FolderCreateRequest,
    FoldersAnalysisResponse,
    LargestFilesResponse,
    MoveNodeRequest,
    NodePathResponse,
    NodeResponse,
    NodeSizeResponse,
    StatisticsResponse,
    TreeNodeResponse,
)
from backend.services.file_service import FileService


router = APIRouter(prefix="/api", tags=["File System"])


def get_file_service(request: Request) -> FileService:
    """Retrieve the FileService instance stored on app state."""
    return request.app.state.file_service


@router.get("/tree", response_model=TreeNodeResponse)
def get_tree(service: FileService = Depends(get_file_service)) -> dict:
    """Retrieve the complete hierarchical tree."""
    return service.get_tree()


@router.post("/folders", response_model=NodeResponse, status_code=status.HTTP_201_CREATED)
def create_folder(
    payload: FolderCreateRequest,
    service: FileService = Depends(get_file_service),
) -> dict:
    """Create a new folder under the specified parent folder."""
    return service.create_folder(parent_id=payload.parent_id, name=payload.name)


@router.post("/files", response_model=NodeResponse, status_code=status.HTTP_201_CREATED)
def create_file(
    payload: FileCreateRequest,
    service: FileService = Depends(get_file_service),
) -> dict:
    """Create a new file under the specified parent folder."""
    return service.create_file(
        parent_id=payload.parent_id,
        name=payload.name,
        size=payload.size,
    )


@router.delete("/nodes/{node_id}", response_model=DeleteNodeResponse)
def delete_node(
    node_id: str,
    service: FileService = Depends(get_file_service),
) -> dict:
    """Delete a file or folder (including all descendants)."""
    return service.delete_node(node_id=node_id)


@router.put("/nodes/{node_id}/move", response_model=NodeResponse)
def move_node(
    node_id: str,
    payload: MoveNodeRequest,
    service: FileService = Depends(get_file_service),
) -> dict:
    """Move a file or folder into a destination folder."""
    return service.move_node(node_id=node_id, target_id=payload.target_id)


@router.get("/nodes/{node_id}/size", response_model=NodeSizeResponse)
def get_node_size(
    node_id: str,
    service: FileService = Depends(get_file_service),
) -> dict:
    """Calculate the recursive size of a file or folder."""
    return service.get_node_size(node_id=node_id)


@router.get("/nodes/{node_id}/path", response_model=NodePathResponse)
def get_node_path(
    node_id: str,
    service: FileService = Depends(get_file_service),
) -> dict:
    """Get the dynamically computed full virtual path of a node."""
    return service.get_node_path(node_id=node_id)


@router.get("/analysis/largest-files", response_model=LargestFilesResponse)
def get_largest_files(
    n: int = Query(default=5, gt=0, description="Number of largest files to return."),
    service: FileService = Depends(get_file_service),
) -> dict:
    """Return the largest N files using the custom Min-Heap algorithm."""
    return service.get_largest_files(n=n)


@router.get("/analysis/statistics", response_model=StatisticsResponse)
def get_statistics(service: FileService = Depends(get_file_service)) -> dict:
    """Return overall disk usage statistics."""
    return service.get_statistics()


@router.get("/analysis/folders", response_model=FoldersAnalysisResponse)
def get_folder_sizes(service: FileService = Depends(get_file_service)) -> dict:
    """Return recursive size information for folders."""
    return service.get_folder_sizes()
