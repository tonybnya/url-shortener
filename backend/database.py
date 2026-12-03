"""
Script Name : database.py
Description : Engine & session dependency
Author      : @tonybnya
"""

import os
from collections.abc import Generator
from typing import Annotated

from dotenv import load_dotenv
from fastapi import Depends
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

load_dotenv()
sqlite_file_name: str | None = os.getenv("sqlite_file_name")
sqlite_url: str = f"sqlite:///{sqlite_file_name}"

connect_args: dict[str, bool] = {"check_same_thread": False}
engine: Engine = create_engine(sqlite_url, connect_args=connect_args)


def create_db_and_tables() -> None:
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
