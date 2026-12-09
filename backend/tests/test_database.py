"""
Script Name : test_database.py
Description : Engine URL selection (DATABASE_URL vs SQLite fallback)
Author      : @tonybnya
"""

import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy.engine.url import make_url

BACKEND_DIR = Path(__file__).resolve().parent.parent


def engine_url_for(database_url: str) -> str:
    env = {**os.environ, "DATABASE_URL": database_url}
    result = subprocess.run(
        [sys.executable, "-c", "import database; print(database.engine.url)"],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def test_engine_falls_back_to_sqlite_without_database_url():
    assert engine_url_for("").startswith("sqlite")


def test_engine_uses_neon_url_with_psycopg_driver():
    url = make_url(engine_url_for("postgresql://user:pass@db.example.com:5432/app"))

    assert url.drivername == "postgresql+psycopg"
    assert url.host == "db.example.com"
