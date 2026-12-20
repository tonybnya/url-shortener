"""
Script Name : admin.py
Description : Admin-only aggregate analytics
Author      : @tonybnya
"""

import csv
import io
import json
from datetime import UTC, datetime, time, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import case, desc, func
from sqlmodel import Session, col, select

from database import SessionDep
from models import DeletedUrl, DeletedUser, ExpiredUrl, Url, User
from routers.auth import CurrentUser
from routers.urls import purge_expired_urls
from schemas import (
    AdminStats,
    DayCount,
    ExpiredLink,
    RecentDeletion,
    RecentLink,
    RecentUserDeletion,
    TopUserStat,
    UserRead,
)

router = APIRouter(prefix="/admin", tags=["admin"])


def _counts(session: Session, model, *conditions) -> list[int]:
    # Total plus one conditional count per condition, in a single query
    # instead of one round trip per metric.
    exprs = [func.count()] + [
        func.coalesce(func.sum(case((condition, 1), else_=0)), 0)
        for condition in conditions
    ]
    row = session.exec(select(*exprs).select_from(model)).one()
    return [int(value) for value in row]


def _daily_counts(
    session: Session, sources: list[tuple[type, str]], days: int = 14
) -> list[DayCount]:
    today = datetime.now(UTC).date()
    start = today - timedelta(days=days - 1)
    start_dt = datetime.combine(start, time.min, tzinfo=UTC)
    counts = {start + timedelta(days=offset): 0 for offset in range(days)}
    for model, column in sources:
        column_attr = getattr(model, column)
        rows = session.scalars(select(column_attr).where(column_attr >= start_dt)).all()
        for value in rows:
            day = (value if value.tzinfo else value.replace(tzinfo=UTC)).date()
            if day in counts:
                counts[day] += 1
    return [
        DayCount(date=day.isoformat(), count=count) for day, count in counts.items()
    ]


@router.get("/stats", response_model=AdminStats)
def admin_stats(user: CurrentUser, session: SessionDep) -> AdminStats:
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )

    purge_expired_urls(session)
    cutoff = datetime.now(UTC) - timedelta(days=7)

    user_total, users_last_7 = _counts(session, User, col(User.created_at) >= cutoff)
    url_total, custom_alias_links, expiring_links, links_last_7 = _counts(
        session,
        Url,
        col(Url.is_custom_alias).is_(True),
        col(Url.expires_at).is_not(None),
        col(Url.created_at) >= cutoff,
    )
    deleted_total, deleted_last_7 = _counts(
        session, DeletedUrl, col(DeletedUrl.deleted_at) >= cutoff
    )
    deleted_users_total, deleted_users_last_7 = _counts(
        session, DeletedUser, col(DeletedUser.deleted_at) >= cutoff
    )
    expired_total, expired_last_7 = _counts(
        session, ExpiredUrl, col(ExpiredUrl.expires_at) >= cutoff
    )

    top_rows = session.exec(
        select(User.username, func.count(col(Url.short_code)))
        .join(Url, col(Url.user_id) == col(User.user_id))
        .group_by(col(User.user_id), col(User.username))
        .order_by(desc(func.count(col(Url.short_code))))
        .limit(10)
    ).all()

    recent_rows = session.exec(
        select(Url, User.username)
        .join(User, col(User.user_id) == col(Url.user_id))
        .order_by(col(Url.created_at).desc())
        .limit(10)
    ).all()

    recent_deletion_rows = session.exec(
        select(DeletedUrl).order_by(col(DeletedUrl.deleted_at).desc()).limit(10)
    ).all()

    recent_user_deletion_rows = session.exec(
        select(DeletedUser).order_by(col(DeletedUser.deleted_at).desc()).limit(10)
    ).all()

    return AdminStats(
        total_users=user_total,
        total_links=url_total,
        custom_alias_links=custom_alias_links,
        expiring_links=expiring_links,
        links_last_7_days=links_last_7,
        users_last_7_days=users_last_7,
        deleted_links_total=deleted_total,
        deleted_links_last_7_days=deleted_last_7,
        deleted_users_total=deleted_users_total,
        deleted_users_last_7_days=deleted_users_last_7,
        expired_links_total=expired_total,
        expired_links_last_7_days=expired_last_7,
        links_by_day=_daily_counts(
            session, [(Url, "created_at"), (DeletedUrl, "url_created_at")]
        ),
        deletions_by_day=_daily_counts(session, [(DeletedUrl, "deleted_at")]),
        expirations_by_day=_daily_counts(session, [(ExpiredUrl, "expires_at")]),
        user_deletions_by_day=_daily_counts(session, [(DeletedUser, "deleted_at")]),
        top_users=[
            TopUserStat(username=username, link_count=link_count)
            for username, link_count in top_rows
        ],
        recent_links=[
            RecentLink(
                short_code=url.short_code,
                title=url.title,
                long_url=url.long_url,
                username=username,
                is_custom_alias=url.is_custom_alias,
                expires_at=url.expires_at,
                created_at=url.created_at,
            )
            for url, username in recent_rows
        ],
        recent_deletions=[
            RecentDeletion(
                short_code=deleted.short_code,
                title=deleted.title,
                long_url=deleted.long_url,
                username=deleted.username,
                was_custom_alias=deleted.was_custom_alias,
                url_created_at=deleted.url_created_at,
                deleted_at=deleted.deleted_at,
            )
            for deleted in recent_deletion_rows
        ],
        recent_user_deletions=[
            RecentUserDeletion(
                username=deleted.username,
                user_created_at=deleted.user_created_at,
                deleted_at=deleted.deleted_at,
            )
            for deleted in recent_user_deletion_rows
        ],
    )


@router.get("/export-data")
def admin_export(
    user: CurrentUser,
    session: SessionDep,
    format: Annotated[Literal["csv", "json"], Query()] = "json",
) -> Response:
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )

    purge_expired_urls(session)
    stamp = datetime.now(UTC).strftime("%Y-%m-%d_%H-%M-%S")

    url_rows = session.exec(
        select(Url, User.username)
        .join(User, col(User.user_id) == col(Url.user_id))
        .order_by(col(Url.created_at).desc())
    ).all()
    urls = [
        RecentLink(
            short_code=url.short_code,
            title=url.title,
            long_url=url.long_url,
            username=username,
            is_custom_alias=url.is_custom_alias,
            expires_at=url.expires_at,
            created_at=url.created_at,
        )
        for url, username in url_rows
    ]

    if format == "csv":
        buffer = io.StringIO()
        writer = csv.DictWriter(
            buffer,
            fieldnames=[
                "short_code",
                "title",
                "long_url",
                "username",
                "is_custom_alias",
                "expires_at",
                "created_at",
            ],
        )
        writer.writeheader()
        for link in urls:
            writer.writerow(link.model_dump(mode="json"))
        return Response(
            content=buffer.getvalue(),
            media_type="text/csv",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="shortli-urls-{stamp}.csv"'
                )
            },
        )

    users = session.scalars(select(User).order_by(col(User.username))).all()
    deleted_rows = session.scalars(
        select(DeletedUrl).order_by(col(DeletedUrl.deleted_at).desc())
    ).all()
    expired_rows = session.scalars(
        select(ExpiredUrl).order_by(col(ExpiredUrl.purged_at).desc())
    ).all()
    deleted_user_rows = session.scalars(
        select(DeletedUser).order_by(col(DeletedUser.deleted_at).desc())
    ).all()
    payload = {
        "exported_at": datetime.now(UTC).isoformat(),
        "users": [UserRead.model_validate(u).model_dump(mode="json") for u in users],
        "urls": [link.model_dump(mode="json") for link in urls],
        "deleted_urls": [
            RecentDeletion(
                short_code=d.short_code,
                title=d.title,
                long_url=d.long_url,
                username=d.username,
                was_custom_alias=d.was_custom_alias,
                url_created_at=d.url_created_at,
                deleted_at=d.deleted_at,
            ).model_dump(mode="json")
            for d in deleted_rows
        ],
        "expired_urls": [
            ExpiredLink(
                short_code=e.short_code,
                title=e.title,
                long_url=e.long_url,
                username=e.username,
                was_custom_alias=e.was_custom_alias,
                expires_at=e.expires_at,
                url_created_at=e.url_created_at,
                purged_at=e.purged_at,
            ).model_dump(mode="json")
            for e in expired_rows
        ],
        "deleted_users": [
            RecentUserDeletion(
                username=d.username,
                user_created_at=d.user_created_at,
                deleted_at=d.deleted_at,
            ).model_dump(mode="json")
            for d in deleted_user_rows
        ],
    }
    return Response(
        content=json.dumps(payload),
        media_type="application/json",
        headers={
            "Content-Disposition": (
                f'attachment; filename="shortli-export-{stamp}.json"'
            )
        },
    )
