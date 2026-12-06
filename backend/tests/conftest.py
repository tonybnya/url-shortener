"""
Script Name : conftest.py
Description : Shared test fixtures
Author      : @tonybnya
"""

import os
import tempfile
from pathlib import Path

import pytest

os.environ["DATABASE_URL"] = (
    f"sqlite+pysqlite:///{Path(tempfile.mkdtemp()) / 'test.db'}"
)


@pytest.fixture
def client():
    from fastapi.testclient import TestClient
    from sqlmodel import SQLModel

    from database import create_db_and_tables, engine
    from main import app
    from routers.auth import limiter

    SQLModel.metadata.drop_all(engine)
    create_db_and_tables()
    limiter.reset()

    with TestClient(app) as test_client:
        yield test_client
