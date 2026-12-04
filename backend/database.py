"""
Script Name : database.py
Description : Engine & session dependency
Author      : @tonybnya
"""

import os
from collections.abc import Generator
from pathlib import Path
from typing import Annotated

from dotenv import load_dotenv
from fastapi import Depends
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.engine.url import URL
from sqlmodel import Session, SQLModel, create_engine

load_dotenv(Path(__file__).resolve().parent / ".env")

sqlite_file_name: str | None = os.getenv("sqlite_file_name")
if not sqlite_file_name or not sqlite_file_name.strip():
    raise RuntimeError("sqlite_file_name is required")

base_dir = Path(__file__).resolve().parent

db_path = Path(sqlite_file_name).expanduser()
if not db_path.is_absolute():
    db_path = base_dir / db_path

db_path.parent.mkdir(parents=True, exist_ok=True)

sqlite_url = URL.create(drivername="sqlite+pysqlite", database=str(db_path))

engine: Engine = create_engine(
    sqlite_url, connect_args={"check_same_thread": False, "timeout": 30}
)


@event.listens_for(engine, "connect")
def enable_sqlite_pragmas(dbapi_connection, connection_record) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def create_db_and_tables() -> None:
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
