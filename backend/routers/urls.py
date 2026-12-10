"""
Script Name : urls.py
Description : Routers for short urls creation & retrieval
Author      : @tonybnya
"""

import csv
import io
import json
import secrets
import string
from datetime import UTC, datetime
from hashlib import sha256
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, select

from cache import delete_cached, get_cached, set_cached
from database import SessionDep
from models import Url, User, snapshot_deleted_url, snapshot_expired_url
from routers.auth import CurrentUser
from schemas import UrlCreate, UrlPage, UrlRead

router = APIRouter(prefix="/urls", tags=["urls"])

ALPHABET = string.ascii_letters + string.digits
RESERVED_ALIASES = {"health", "assets", "export"}
MAX_CODE_ATTEMPTS = 5
LONG_URL_CACHE_TTL_SECONDS = 60 * 60 * 24


def hash_long_url(long_url: str) -> str:
    return sha256(long_url.encode("utf-8")).hexdigest()


def long_url_cache_key(user_id: UUID, long_url: str) -> str:
    return f"url:{user_id}:{hash_long_url(long_url)}"


def find_user_url(session: Session, user_id: UUID, url_hash: str) -> Url | None:
    return session.scalars(
        select(Url)
        .where(
            col(Url.user_id) == user_id,
            col(Url.url_hash) == url_hash,
        )
        .order_by(col(Url.created_at).desc())
    ).first()


def apply_title(session: Session, url: Url, title: str | None) -> Url:
    if title is not None and url.title != title:
        url.title = title
        session.commit()
        session.refresh(url)
    return url


def generate_short_code() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(6))


def is_expired(url: Url) -> bool:
    if url.expires_at is None:
        return False
    expires_at = url.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    return expires_at <= datetime.now(UTC)


def purge_expired_urls(session: Session, user_id: UUID | None = None) -> int:
    query = select(Url).where(
        col(Url.expires_at).is_not(None),
        col(Url.expires_at) <= datetime.now(UTC),
    )
    if user_id is not None:
        query = query.where(col(Url.user_id) == user_id)
    expired = session.scalars(query).all()
    for url in expired:
        owner = session.get(User, url.user_id)
        session.add(snapshot_expired_url(url, owner.username if owner else "unknown"))
        delete_cached(f"redirect:{url.short_code}")
        session.delete(url)
    if expired:
        session.commit()
    return len(expired)


@router.post("", response_model=UrlRead, status_code=status.HTTP_201_CREATED)
def create_url(
    url_data: UrlCreate,
    user: CurrentUser,
    session: SessionDep,
    response: Response,
) -> Url:
    custom_alias = url_data.custom_alias
    # "health", "assets" and "export" collide with root-level routes and
    # paths, so they can never redirect. Reject them (any case) as taken
    # before dedupe, with the same 409 the dashboard displays for taken
    # codes.
    if custom_alias is not None and custom_alias.lower() in RESERVED_ALIASES:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Short code already exists"
        )
    long_url = str(url_data.long_url)
    url_hash = hash_long_url(long_url)
    cache_key = long_url_cache_key(user.user_id, long_url)

    # One row per user per destination: re-submitting a known long URL returns
    # the existing short code (200) instead of minting another one, whatever
    # alias or expiry is requested. Expired rows are purged first so they do
    # not block a fresh code. Redis is only a shortcut.
    purge_expired_urls(session, user_id=user.user_id)

    cached_code = get_cached(cache_key)
    if cached_code is not None:
        cached_url = session.get(Url, cached_code)
        if (
            cached_url is not None
            and cached_url.user_id == user.user_id
            and cached_url.long_url == long_url
        ):
            response.status_code = status.HTTP_200_OK
            return apply_title(session, cached_url, url_data.title)

    existing_url = find_user_url(session, user.user_id, url_hash)
    if existing_url is not None:
        set_cached(cache_key, existing_url.short_code, LONG_URL_CACHE_TTL_SECONDS)
        response.status_code = status.HTTP_200_OK
        return apply_title(session, existing_url, url_data.title)

    attempts = 1 if custom_alias else MAX_CODE_ATTEMPTS

    for _ in range(attempts):
        url = Url(
            short_code=custom_alias or generate_short_code(),
            is_custom_alias=custom_alias is not None,
            long_url=long_url,
            url_hash=url_hash,
            title=url_data.title,
            user_id=user.user_id,
            expires_at=url_data.expires_at,
        )
        session.add(url)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            # A concurrent create won the race: the partial unique index
            # rejected this row, so return the winner instead of 409.
            existing_url = find_user_url(session, user.user_id, url_hash)
            if existing_url is not None:
                response.status_code = status.HTTP_200_OK
                return apply_title(session, existing_url, url_data.title)
            continue
        session.refresh(url)
        set_cached(cache_key, url.short_code, LONG_URL_CACHE_TTL_SECONDS)
        return url

    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT, detail="Short code already exists"
    )


@router.get("", response_model=UrlPage)
def list_urls(
    user: CurrentUser,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    q: str = "",
    kind: Annotated[Literal["all", "custom", "standard"], Query()] = "all",
    expiry: Annotated[Literal["all", "never", "expiring"], Query()] = "all",
) -> UrlPage:
    purge_expired_urls(session, user_id=user.user_id)

    conditions = [col(Url.user_id) == user.user_id]
    query = q.strip()
    if query:
        escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        conditions.append(
            or_(
                col(Url.title).ilike(pattern, escape="\\"),
                col(Url.long_url).ilike(pattern, escape="\\"),
                col(Url.short_code).ilike(pattern, escape="\\"),
            )
        )
    if kind == "custom":
        conditions.append(col(Url.is_custom_alias).is_(True))
    elif kind == "standard":
        conditions.append(col(Url.is_custom_alias).is_(False))
    if expiry == "never":
        conditions.append(col(Url.expires_at).is_(None))
    elif expiry == "expiring":
        conditions.append(col(Url.expires_at).is_not(None))

    total = (
        session.scalar(select(func.count()).select_from(Url).where(*conditions)) or 0
    )
    items = list(
        session.scalars(
            select(Url)
            .where(*conditions)
            .order_by(col(Url.created_at).desc())
            .offset(offset)
            .limit(limit)
        ).all()
    )
    return UrlPage(items=items, total=total)


@router.get("/export-data")
def export_user_urls(
    user: CurrentUser,
    session: SessionDep,
    format: Annotated[Literal["csv", "json"], Query()] = "json",
) -> Response:
    purge_expired_urls(session, user_id=user.user_id)
    urls = session.scalars(
        select(Url)
        .where(col(Url.user_id) == user.user_id)
        .order_by(col(Url.created_at).desc())
    ).all()
    rows = [UrlRead.model_validate(url).model_dump(mode="json") for url in urls]
    stamp = datetime.now(UTC).strftime("%Y-%m-%d_%H-%M-%S")

    if format == "csv":
        buffer = io.StringIO()
        writer = csv.DictWriter(
            buffer,
            fieldnames=[
                "short_code",
                "is_custom_alias",
                "long_url",
                "title",
                "created_at",
                "expires_at",
            ],
        )
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row[key] for key in writer.fieldnames})
        return Response(
            content=buffer.getvalue(),
            media_type="text/csv",
            headers={
                "Content-Disposition": f'attachment; filename="my-urls-{stamp}.csv"'
            },
        )
    return Response(
        content=json.dumps(rows),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="my-urls-{stamp}.json"'},
    )


def redirect_target(session: Session, short_code: str) -> str | None:
    cache_key = f"redirect:{short_code}"
    cached_url = get_cached(cache_key)
    if cached_url is not None:
        return cached_url

    url = session.get(Url, short_code)
    if url is not None and is_expired(url):
        owner = session.get(User, url.user_id)
        session.add(snapshot_expired_url(url, owner.username if owner else "unknown"))
        delete_cached(cache_key)
        session.delete(url)
        session.commit()
        url = None
    if url is None:
        return None
    ttl = 3600
    if url.expires_at is not None:
        expires_at = url.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        ttl = min(ttl, max(int((expires_at - datetime.now(UTC)).total_seconds()), 1))
    set_cached(cache_key, url.long_url, ttl)
    return url.long_url


@router.get("/{short_code}")
def redirect(short_code: str, session: SessionDep) -> RedirectResponse:
    target = redirect_target(session, short_code)
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Short URL not found"
        )
    return RedirectResponse(target)


@router.delete("/{short_code}", status_code=status.HTTP_204_NO_CONTENT)
def delete_url(short_code: str, user: CurrentUser, session: SessionDep) -> Response:
    url = session.get(Url, short_code)
    # 404 for another user's code too, so ownership is not leaked.
    if url is None or url.user_id != user.user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Short URL not found"
        )
    session.add(snapshot_deleted_url(url, user.username))
    session.delete(url)
    session.commit()
    delete_cached(long_url_cache_key(user.user_id, url.long_url))
    delete_cached(f"redirect:{short_code}")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
