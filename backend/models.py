"""
Script Name : models.py
Description : Database models
Author      : @tonybnya
"""

from datetime import UTC, datetime
from os import getenv
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, Index, text
from sqlmodel import Field, SQLModel


class User(SQLModel, table=True):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "length(trim(username)) BETWEEN 3 AND 20",
            name="ck_users_username_length",
        ),
    )

    user_id: UUID = Field(default_factory=uuid4, primary_key=True)
    username: str = Field(min_length=3, max_length=20, unique=True, index=True)
    password_hash: str = Field(max_length=255)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), nullable=False
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), nullable=False
    )

    @property
    def is_admin(self) -> bool:
        # Admins are named by the ADMIN_USERNAME env var (comma-separated),
        # so no role column or migration is needed.
        admins = {
            name.strip()
            for name in getenv("ADMIN_USERNAME", "").split(",")
            if name.strip()
        }
        return self.username in admins


class Url(SQLModel, table=True):
    __tablename__ = "urls"
    __table_args__ = (
        CheckConstraint("length(short_code) = 6", name="ck_urls_short_code_length"),
        CheckConstraint(
            "title IS NULL OR length(trim(title)) BETWEEN 1 AND 100",
            name="ck_urls_title_length",
        ),
        # One standard row per user per destination. Custom-alias and
        # expiring rows are explicit separate links and stay unconstrained.
        Index(
            "uq_urls_user_url_hash_standard",
            "user_id",
            "url_hash",
            unique=True,
            postgresql_where=text("is_custom_alias = false AND expires_at IS NULL"),
            sqlite_where=text("is_custom_alias = 0 AND expires_at IS NULL"),
        ),
    )

    short_code: str = Field(primary_key=True, min_length=6, max_length=6)
    is_custom_alias: bool = Field(default=False, nullable=False)
    long_url: str = Field(max_length=2048, nullable=False)
    url_hash: str = Field(max_length=64, nullable=False)
    title: str | None = Field(default=None, max_length=100, nullable=True)
    user_id: UUID = Field(
        foreign_key="users.user_id", ondelete="CASCADE", index=True, nullable=False
    )
    expires_at: datetime | None = Field(default=None, nullable=True)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), nullable=False
    )


class DeletedUrl(SQLModel, table=True):
    """Snapshot of a url at explicit user-deletion time, for admin stats.

    A separate table (created by create_all on existing databases) so the
    live urls table needs no migration. Expiry purges are not recorded.
    """

    __tablename__ = "deleted_urls"

    deleted_id: UUID = Field(default_factory=uuid4, primary_key=True)
    short_code: str = Field(max_length=6, nullable=False, index=True)
    long_url: str = Field(max_length=2048, nullable=False)
    title: str | None = Field(default=None, max_length=100, nullable=True)
    username: str = Field(max_length=20, nullable=False)
    was_custom_alias: bool = Field(default=False, nullable=False)
    expires_at: datetime | None = Field(default=None, nullable=True)
    url_created_at: datetime = Field(nullable=False)
    deleted_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), nullable=False
    )


def snapshot_deleted_url(url: Url, username: str) -> DeletedUrl:
    return DeletedUrl(
        short_code=url.short_code,
        long_url=url.long_url,
        title=url.title,
        username=username,
        was_custom_alias=url.is_custom_alias,
        expires_at=url.expires_at,
        url_created_at=url.created_at,
    )


class DeletedUser(SQLModel, table=True):
    """Snapshot of a user at account-deletion time, for admin stats.

    A separate table (created by create_all on existing databases) so the
    live users table needs no migration. Password hashes are never copied.
    """

    __tablename__ = "deleted_users"

    deleted_id: UUID = Field(default_factory=uuid4, primary_key=True)
    username: str = Field(max_length=20, nullable=False, index=True)
    user_created_at: datetime = Field(nullable=False)
    user_updated_at: datetime = Field(nullable=False)
    deleted_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), nullable=False
    )


def snapshot_deleted_user(user: User) -> DeletedUser:
    return DeletedUser(
        username=user.username,
        user_created_at=user.created_at,
        user_updated_at=user.updated_at,
    )


class ExpiredUrl(SQLModel, table=True):
    """Snapshot of a url when it is purged for passing its expiry.

    Recorded by purge_expired_urls and the redirect expiry branch so the
    admin expired counter survives the row's deletion.
    """

    __tablename__ = "expired_urls"

    expired_id: UUID = Field(default_factory=uuid4, primary_key=True)
    short_code: str = Field(max_length=6, nullable=False, index=True)
    long_url: str = Field(max_length=2048, nullable=False)
    title: str | None = Field(default=None, max_length=100, nullable=True)
    username: str = Field(max_length=20, nullable=False)
    was_custom_alias: bool = Field(default=False, nullable=False)
    expires_at: datetime | None = Field(default=None, nullable=True)
    url_created_at: datetime = Field(nullable=False)
    purged_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), nullable=False
    )


def snapshot_expired_url(url: Url, username: str) -> ExpiredUrl:
    return ExpiredUrl(
        short_code=url.short_code,
        long_url=url.long_url,
        title=url.title,
        username=username,
        was_custom_alias=url.is_custom_alias,
        expires_at=url.expires_at,
        url_created_at=url.created_at,
    )
