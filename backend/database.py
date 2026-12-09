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
from sqlalchemy.engine.url import URL, make_url
from sqlmodel import Session, SQLModel, create_engine

load_dotenv(Path(__file__).resolve().parent / ".env")

database_url = os.getenv("DATABASE_URL", "").strip()
if database_url:
    parsed_url = make_url(database_url)
    # Providers like Neon hand out postgresql://...; pin the psycopg dialect
    # explicitly instead of relying on SQLAlchemy's psycopg2 default.
    if parsed_url.drivername in {"postgresql", "postgres"}:
        parsed_url = parsed_url.set(drivername="postgresql+psycopg")
    engine_url: str | URL = parsed_url
else:
    # No DATABASE_URL means local/dev use: a SQLite file next to this module.
    # Any hosted deploy must set DATABASE_URL (e.g. Neon); the container
    # filesystem is ephemeral, so SQLite there loses data on redeploy.
    engine_url = f"sqlite+pysqlite:///{Path(__file__).resolve().parent / 'database.db'}"

is_sqlite = str(engine_url).startswith("sqlite")

engine: Engine = create_engine(
    engine_url,
    # prepare_threshold=None disables server-side prepared statements, which
    # break behind Pooled connections (Neon pooler, PgBouncer transaction mode).
    # pool_pre_ping discards pooled connections closed while idle (Neon scale
    # to zero) instead of failing the first query with an SSL error.
    connect_args=(
        {"check_same_thread": False, "timeout": 30}
        if is_sqlite
        else {"prepare_threshold": None}
    ),
    pool_pre_ping=not is_sqlite,
)

if is_sqlite:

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
