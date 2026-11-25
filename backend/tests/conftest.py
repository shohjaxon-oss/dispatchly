"""conftest.py — shared pytest fixtures for backend tests."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def app():
    """Create the FastAPI app once per test session."""
    from app.main import create_app

    return create_app()


@pytest.fixture(scope="session")
def client(app):
    """Synchronous test client for unit tests (no real DB)."""
    with TestClient(app) as c:
        yield c
