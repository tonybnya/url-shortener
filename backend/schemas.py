"""
Script Name : schemas.py
Description : Request and response schemas
Author      : @tonybnya
"""

from datetime import datetime
from typing import Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel
from sqlmodel import Field, SQLModel

T = TypeVar("T")


class APIResponse(BaseModel, Generic[T]):
    data: T


class UserRead(SQLModel):
    user_id: UUID
    username: str
    created_at: datetime
    updated_at: datetime


class UserCreate(SQLModel):
    username: str = Field(max_length=20)
    password: str


class UserUpdate(SQLModel):
    username: str | None = Field(default=None, max_length=20)


class UrlCreate(SQLModel):
    long_url: str = Field(max_length=2048)
    custom_alias: str | None = Field(default=None, min_length=6, max_length=6)
    expires_at: datetime | None = None


class UrlRead(SQLModel):
    short_code: str
    is_custom_alias: bool
    long_url: str
    user_id: UUID
    expires_at: datetime | None
    created_at: datetime


class UrlCursorPage(BaseModel, Generic[T]):
    data: T
    next: str | None = None
    has_more: bool


class UrlOffsetPage(BaseModel, Generic[T]):
    data: T
    next: str | None
    prev: str | None
    count: int
