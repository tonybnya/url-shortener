"""
Script Name : admin.py
Description : Admin-only aggregate analytics
Author      : @tonybnya
"""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import desc, func
from sqlmodel import Session, col, select

from database import SessionDep
from models import Url, User
from routers.auth import CurrentUser
from routers.urls import purge_expired_urls
from schemas import AdminStats, RecentLink, TopUserStat

router = APIRouter(prefix="/admin", tags=["admin"])


def _count(session: Session, model, *conditions) -> int:
    return (
        session.scalar(select(func.count()).select_from(model).where(*conditions)) or 0
    )


@router.get("/stats", response_model=AdminStats)
def admin_stats(user: CurrentUser, session: SessionDep) -> AdminStats:
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )

    purge_expired_urls(session)
    cutoff = datetime.now(UTC) - timedelta(days=7)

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

    return AdminStats(
        total_users=_count(session, User),
        total_links=_count(session, Url),
        custom_alias_links=_count(session, Url, col(Url.is_custom_alias).is_(True)),
        expiring_links=_count(session, Url, col(Url.expires_at).is_not(None)),
        links_last_7_days=_count(session, Url, col(Url.created_at) >= cutoff),
        users_last_7_days=_count(session, User, col(User.created_at) >= cutoff),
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
    )
