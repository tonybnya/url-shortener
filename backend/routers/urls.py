"""
Script Name : urls.py
Description : Routers for short urls creation & retrieval
Author      : @tonybnya
"""

import secrets
import string
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import RedirectResponse
from sqlalchemy.exc import IntegrityError
from sqlmodel import col, select

from database import SessionDep
from models import Url
from routers.auth import CurrentUser
from schemas import UrlCreate, UrlRead

router = APIRouter(prefix="/urls", tags=["urls"])

ALPHABET = string.ascii_letters + string.digits
MAX_CODE_ATTEMPTS = 5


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
    attempts = 1 if custom_alias else MAX_CODE_ATTEMPTS

    for _ in range(attempts):
        url = Url(
            short_code=custom_alias or generate_short_code(),
            is_custom_alias=custom_alias is not None,
            long_url=str(url_data.long_url),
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
