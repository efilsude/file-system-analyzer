"""FastAPI application entry point for File System Explorer & Disk Usage Analyzer."""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.api.routes import router as api_router
from backend.services.file_service import (
    DuplicateNameError,
    FileService,
    IntegrationNotReadyError,
    InvalidOperationError,
    NodeNotFoundError,
    ServiceError,
    ValidationServiceError,
)


logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

ERROR_STATUS_MAP: dict[type[ServiceError], int] = {
    NodeNotFoundError: status.HTTP_404_NOT_FOUND,
    DuplicateNameError: status.HTTP_409_CONFLICT,
    InvalidOperationError: status.HTTP_400_BAD_REQUEST,
    ValidationServiceError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    IntegrationNotReadyError: status.HTTP_503_SERVICE_UNAVAILABLE,
}


def seed_demo_data(fs: object) -> None:
    """Populate initial demo tree strictly through FileSystem mutation methods."""
    root = fs.get_root()  # type: ignore[attr-defined]
    if getattr(root, "children", []):
        return

    docs = fs.add_folder(root.id, "Documents")  # type: ignore[attr-defined]
    fs.add_file(docs.id, "report.pdf", 2_500_000)  # type: ignore[attr-defined]
    fs.add_file(docs.id, "notes.txt", 1_200)  # type: ignore[attr-defined]

    projects = fs.add_folder(root.id, "Projects")  # type: ignore[attr-defined]
    fs.add_file(projects.id, "app.py", 8_400)  # type: ignore[attr-defined]
    data_dir = fs.add_folder(projects.id, "data")  # type: ignore[attr-defined]
    fs.add_file(data_dir.id, "big.bin", 50_000_000)  # type: ignore[attr-defined]

    photos = fs.add_folder(root.id, "Photos")  # type: ignore[attr-defined]
    fs.add_file(photos.id, "img.jpg", 3_200_000)  # type: ignore[attr-defined]


def create_app(
    file_service: FileService | None = None,
    seed_demo: bool = True,
) -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="File System Explorer & Disk Usage Analyzer",
        description="Virtual file system management and disk usage analysis API.",
        version="1.0.0",
    )

    if file_service is None:
        service = FileService()
        if seed_demo and service._file_system is not None:
            seed_demo_data(service._file_system)
    else:
        service = file_service

    app.state.file_service = service

    # Register API routes first so static routes never conflict with /api/*.
    app.include_router(api_router)

    @app.exception_handler(ServiceError)
    async def handle_service_error(_request: Request, exc: ServiceError) -> JSONResponse:
        http_status = ERROR_STATUS_MAP.get(type(exc), status.HTTP_400_BAD_REQUEST)
        return JSONResponse(
            status_code=http_status,
            content={"detail": exc.message, "error_code": exc.error_code},
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors = exc.errors()
        first_msg = errors[0].get("msg", "Invalid request input.") if errors else "Invalid request input."
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": first_msg, "error_code": "validation_error"},
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server error: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "detail": "An unexpected internal server error occurred.",
                "error_code": "internal_server_error",
            },
        )

    # Mount frontend static directories under dedicated prefixes to avoid /api collisions.
    for subdir in ("css", "js", "assets"):
        dir_path = FRONTEND_DIR / subdir
        if dir_path.is_dir():
            app.mount(f"/{subdir}", StaticFiles(directory=str(dir_path)), name=subdir)

    @app.get("/", include_in_schema=False)
    async def serve_index() -> FileResponse:
        index_path = FRONTEND_DIR / "index.html"
        return FileResponse(str(index_path))

    return app


app = create_app(seed_demo=True)
