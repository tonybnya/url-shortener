"""
Script Name : schemas.py
Description : Request and response schemas
Author      : @tonybnya
"""

import re
from datetime import datetime
from typing import Generic, TypeVar
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, HttpUrl, field_validator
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
    username: str = Field(min_length=3, max_length=20)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("username")
    @classmethod
    def username_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Username must not be blank")
        return value


class UserUpdate(SQLModel):
    username: str | None = Field(default=None, min_length=3, max_length=20)

    @field_validator("username")
    @classmethod
    def username_not_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Username must not be blank")
        return value


class UrlCreate(SQLModel):
    long_url: HttpUrl = Field(max_length=2048)
    custom_alias: str | None = Field(default=None, min_length=6, max_length=6)
    expires_at: AwareDatetime | None = None

    @field_validator("custom_alias")
    @classmethod
    def alias_charset(cls, value: str | None) -> str | None:
        if value is not None and not re.fullmatch(r"[A-Za-z0-9_-]{6}", value):
            raise ValueError("Alias must be 6 letters, digits, '-' or '_'")
        return value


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
