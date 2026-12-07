"""
Script Name : urls.py
Description : Routers for short urls creation & retrieval
Author      : @tonybnya
"""

import secrets
import string
from datetime import UTC, datetime
from hashlib import sha256
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import RedirectResponse
from sqlalchemy.exc import IntegrityError
from sqlmodel import col, select

from cache import get_cached, set_cached
from database import SessionDep
from models import Url
from routers.auth import CurrentUser
from schemas import UrlCreate, UrlRead

router = APIRouter(prefix="/urls", tags=["urls"])

ALPHABET = string.ascii_letters + string.digits
MAX_CODE_ATTEMPTS = 5
LONG_URL_CACHE_TTL_SECONDS = 60 * 60 * 24


def long_url_cache_key(user_id: UUID, long_url: str) -> str:
    url_hash = sha256(long_url.encode("utf-8")).hexdigest()
    return f"url:{user_id}:{url_hash}"


def generate_short_code() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(6))


def is_expired(url: Url) -> bool:
    if url.expires_at is None:
        return False
    expires_at = url.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    return expires_at <= datetime.now(UTC)


@router.post("", response_model=UrlRead, status_code=status.HTTP_201_CREATED)
def create_url(url_data: UrlCreate, user: CurrentUser, session: SessionDep) -> Url:
    custom_alias = url_data.custom_alias
    long_url = str(url_data.long_url)
    cache_key = long_url_cache_key(user.user_id, long_url)

    # Dedupe per user: re-submitting the same long URL returns the existing
    # short code. Skipped for custom aliases and expiring URLs, which are
    # explicit new rows. Redis is only a shortcut; the database decides.
    if custom_alias is None and url_data.expires_at is None:
        cached_code = get_cached(cache_key)
        if cached_code is not None:
            cached_url = session.get(Url, cached_code)
            if (
                cached_url is not None
                and cached_url.user_id == user.user_id
                and cached_url.long_url == long_url
                and not is_expired(cached_url)
            ):
                return cached_url

        existing_url = session.scalars(
            select(Url)
            .where(col(Url.user_id) == user.user_id, col(Url.long_url) == long_url)
            .order_by(col(Url.created_at).desc())
        ).first()
        if existing_url is not None and not is_expired(existing_url):
            set_cached(
                cache_key, existing_url.short_code, LONG_URL_CACHE_TTL_SECONDS
            )
            return existing_url

    attempts = 1 if custom_alias else MAX_CODE_ATTEMPTS

    for _ in range(attempts):
        url = Url(
            short_code=custom_alias or generate_short_code(),
            is_custom_alias=custom_alias is not None,
            long_url=long_url,
            title=url_data.title,
            user_id=user.user_id,
            expires_at=url_data.expires_at,
        )
        session.add(url)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            continue
        session.refresh(url)
        if url.expires_at is None:
            set_cached(cache_key, url.short_code, LONG_URL_CACHE_TTL_SECONDS)
        return url

    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT, detail="Short code already exists"
    )


@router.get("", response_model=list[UrlRead])
def list_urls(
    user: CurrentUser,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[Url]:
    return list(
        session.scalars(
            select(Url)
            .where(Url.user_id == user.user_id)
            .order_by(col(Url.created_at).desc())
            .limit(limit)
        ).all()
    )


@router.get("/{short_code}")
def redirect(short_code: str, session: SessionDep) -> RedirectResponse:
    url = session.get(Url, short_code)
    if url is None or is_expired(url):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Short URL not found"
        )
    return RedirectResponse(url.long_url)
