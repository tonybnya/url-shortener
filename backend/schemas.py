"""
Script Name : schemas.py
Description : Request and response schemas
Author      : @tonybnya
"""

from datetime import datetime

from sqlmodel import SQLModel


class UserRead(SQLModel):
    user_id: str
    username: str
    created_at: datetime
    updated_at: datetime


class UserCreate(SQLModel):
    username: str
    password: str


class UserUpdate(SQLModel):
    username: str | None = None
