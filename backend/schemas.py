"""
Script Name : schemas.py
Description : Request and response schemas
Author      : @tonybnya
"""

import re
from datetime import datetime
from uuid import UUID

from pydantic import AwareDatetime, HttpUrl, field_validator
from sqlmodel import Field, SQLModel


class UserRead(SQLModel):
    user_id: UUID
    username: str
    created_at: datetime
    updated_at: datetime
    is_admin: bool = False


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


class PasswordChange(SQLModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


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
    title: str | None = Field(default=None, max_length=100)
    custom_alias: str | None = Field(default=None, min_length=6, max_length=6)
    expires_at: AwareDatetime | None = None

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None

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
    title: str | None
    user_id: UUID
    expires_at: datetime | None
    created_at: datetime


class UrlPage(SQLModel):
    items: list[UrlRead]
    total: int


class UrlPreviewRequest(SQLModel):
    url: HttpUrl = Field(max_length=2048)


class UrlPreview(SQLModel):
    title: str | None = None
    description: str | None = None
    tags: list[str] = Field(default_factory=list)
    alias_suggestions: list[str] = Field(default_factory=list)
    reachable: bool = True
    http_status: int | None = None


class TopUserStat(SQLModel):
    username: str
    link_count: int


class RecentLink(SQLModel):
    short_code: str
    title: str | None
    long_url: str
    username: str
    is_custom_alias: bool
    expires_at: datetime | None
    created_at: datetime


class DayCount(SQLModel):
    date: str
    count: int


class RecentDeletion(SQLModel):
    short_code: str
    title: str | None
    long_url: str
    username: str
    was_custom_alias: bool
    url_created_at: datetime
    deleted_at: datetime


class ExpiredLink(SQLModel):
    short_code: str
    title: str | None
    long_url: str
    username: str
    was_custom_alias: bool
    expires_at: datetime | None
    url_created_at: datetime
    purged_at: datetime


class RecentUserDeletion(SQLModel):
    username: str
    user_created_at: datetime
    deleted_at: datetime


class AdminStats(SQLModel):
    total_users: int
    total_links: int
    custom_alias_links: int
    expiring_links: int
    links_last_7_days: int
    users_last_7_days: int
    deleted_links_total: int
    deleted_links_last_7_days: int
    deleted_users_total: int
    deleted_users_last_7_days: int
    expired_links_total: int
    expired_links_last_7_days: int
    links_by_day: list[DayCount]
    deletions_by_day: list[DayCount]
    expirations_by_day: list[DayCount]
    user_deletions_by_day: list[DayCount]
    top_users: list[TopUserStat]
    recent_links: list[RecentLink]
    recent_deletions: list[RecentDeletion]
    recent_user_deletions: list[RecentUserDeletion]
