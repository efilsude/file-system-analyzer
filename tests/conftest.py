"""Shared pytest fixtures for the File System Explorer test suite."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.main import create_app


@pytest.fixture()
def integration_client() -> TestClient:
    """Provide a TestClient backed by real Core + Algorithms with an empty tree."""
    app = create_app(seed_demo=False)
    return TestClient(app, raise_server_exceptions=False)
