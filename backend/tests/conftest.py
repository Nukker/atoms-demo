"""Shared pytest fixtures: isolated temp DB + TestClient."""
import os
import tempfile

import pytest


@pytest.fixture()
def client():
    # Point the app at a throwaway SQLite file before importing anything that
    # reads settings (settings are lru_cached).
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    os.environ["DATABASE_PATH"] = path
    os.environ["JWT_SECRET"] = "test-secret"
    os.environ["ANTHROPIC_AUTH_TOKEN"] = ""  # force mock LLM

    from app.config import get_settings

    get_settings.cache_clear()
    from app.db import init_db

    init_db()

    from fastapi.testclient import TestClient
    from app.main import app

    with TestClient(app) as c:
        yield c

    os.remove(path)
