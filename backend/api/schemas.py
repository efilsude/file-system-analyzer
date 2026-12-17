"""Pydantic request and response schemas for the Virtual File System API."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator


NodeId = str | int


def _validate_non_empty_name(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Name cannot be empty or whitespace.")
    if "/" in cleaned or "\\" in cleaned:
        raise ValueError("Name cannot contain path separators ('/' or '\\').")
    return cleaned


class FolderCreateRequest(BaseModel):
    """Request body for creating a new folder."""

    parent_id: NodeId = Field(..., description="ID of the parent folder.")
    name: str = Field(..., min_length=1, max_length=255, description="Folder name.")

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _validate_non_empty_name(value)


class FileCreateRequest(BaseModel):
    """Request body for creating a new file."""

    parent_id: NodeId = Field(..., description="ID of the parent folder.")
    name: str = Field(..., min_length=1, max_length=255, description="File name.")
    size: int = Field(..., ge=0, description="File size in bytes (non-negative integer).")

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _validate_non_empty_name(value)


class MoveNodeRequest(BaseModel):
    """Request body for moving a file or folder."""

    target_id: NodeId = Field(..., description="ID of the destination folder.")


class NodeResponse(BaseModel):
    """Serialized representation of a single node."""

    id: str
    name: str
    type: str
    size: int
    parent_id: str | None = None


class TreeNodeResponse(NodeResponse):
    """Recursive serialized representation of the General Tree."""

    children: list[TreeNodeResponse] = Field(default_factory=list)


class DeleteNodeResponse(BaseModel):
    """Response body after deleting a node."""

    message: str
    deleted_id: str


class NodeSizeResponse(BaseModel):
    """Response body for recursive size calculation."""

    id: str
    name: str
    type: str
    size: int


class NodePathResponse(BaseModel):
    """Response body for full virtual path lookup."""

    id: str
    path: str


class LargestFilesResponse(BaseModel):
    """Response body for the largest N files analysis."""

    n: int
    files: list[dict[str, Any]]


class StatisticsResponse(BaseModel):
    """Response body for disk usage statistics."""

    total_size: int
    file_count: int
    folder_count: int


class FoldersAnalysisResponse(BaseModel):
    """Response body for folder size breakdown."""

    folders: list[dict[str, Any]]


class ErrorResponse(BaseModel):
    """Consistent error response structure."""

    detail: str
    error_code: str
