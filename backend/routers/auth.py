"""
Script Name : auth.py
Description : Authentication routers
Author      : @tonybnya
"""

import logging
import os
from datetime import UTC, datetime
from typing import Annotated

import jwt
import redis
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError
from sqlmodel import col, select

from cache import delete_cached
from database import SessionDep
from models import Url, User, snapshot_deleted_url, snapshot_deleted_user
from schemas import PasswordChange, UserCreate, UserRead
from security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])
bearer_scheme = HTTPBearer(auto_error=False)

# Owner of urls shortened without an account. A real user row (never able to
# log in: its password hash can never match) so existing ownership, dedupe,
# snapshot, and admin logic keep working with no schema change. Registration
# of this name is rejected below.
GUEST_USERNAME = "__guest__"


def build_limiter(redis_url: str | None = None) -> Limiter:
    # Shared Redis storage when REDIS_URL is set, so limits survive restarts
    # and apply across workers. Falls back to per-process in-memory storage
    # when REDIS_URL is unset or Redis cannot be reached.
    url = (redis_url if redis_url is not None else os.getenv("REDIS_URL", "")).strip()
    if url:
        try:
            redis.Redis.from_url(url, socket_connect_timeout=5, socket_timeout=5).ping()
            return Limiter(key_func=get_remote_address, storage_uri=url)
        except redis.RedisError as exc:
            # Exception class only: the Redis URL may embed credentials.
            logger.warning(
                "Redis unreachable (%s), using in-memory rate limiting",
                exc.__class__.__name__,
            )
    return Limiter(key_func=get_remote_address)


# Per-IP limit on login attempts (5/minute, see the login route below).
limiter = build_limiter()


class LoginRequest(UserCreate):
    """JSON login body: username & password"""


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(user_data: UserCreate, session: SessionDep) -> User:
    if user_data.username == GUEST_USERNAME:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Username already exists"
        )
    user = User(
        username=user_data.username, password_hash=hash_password(user_data.password)
    )
    session.add(user)

    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Username already exists"
        )

    session.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
@limiter.limit("5/minute")
def login(request: Request, credentials: LoginRequest, session: SessionDep) -> dict:
    user = session.scalars(
        select(User).where(User.username == credentials.username)
    ).first()

    # Always verify one Argon2 hash, against the dummy when the user is
    # missing, so unknown-user and wrong-password logins take the same time.
    password_hash = user.password_hash if user is not None else DUMMY_PASSWORD_HASH
    password_ok = verify_password(credentials.password, password_hash)
    if user is None or not password_ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return {
        "access_token": create_access_token(user.user_id),
        "token_type": "bearer",
        "user": user,
    }


def _load_user(auth: HTTPAuthorizationCredentials, session: SessionDep) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired access token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        user_id = decode_access_token(auth.credentials)
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise unauthorized

    user = session.get(User, user_id)
    if user is None:
        raise unauthorized

    return user


def get_current_user(
    auth: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: SessionDep,
) -> User:
    if auth is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _load_user(auth, session)


def get_optional_current_user(
    auth: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: SessionDep,
) -> User | None:
    # No header means guest. A present-but-invalid token still 401s, so a
    # signed-in user with an expired session never silently creates a guest
    # link they cannot manage.
    if auth is None:
        return None
    return _load_user(auth, session)


CurrentUser = Annotated[User, Depends(get_current_user)]
OptionalCurrentUser = Annotated[User | None, Depends(get_optional_current_user)]


@router.get("/me", response_model=UserRead)
def read_current_user(user: CurrentUser) -> User:
    return user


# Rate-limited like login: each call tests a password guess against the hash.
# Existing JWTs stay valid until they expire (stateless, no revocation list).
@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("5/minute")
def change_password(
    request: Request,
    data: PasswordChange,
    user: CurrentUser,
    session: SessionDep,
) -> Response:
    if not verify_password(data.current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Current password is incorrect",
        )
    user.password_hash = hash_password(data.new_password)
    user.updated_at = datetime.now(UTC)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_current_user(user: CurrentUser, session: SessionDep) -> None:
    urls = session.scalars(select(Url).where(col(Url.user_id) == user.user_id)).all()
    session.add(snapshot_deleted_user(user))
    session.add_all(snapshot_deleted_url(url, user.username) for url in urls)
    for url in urls:
        delete_cached(f"redirect:{url.short_code}")
    session.exec(delete(Url).where(col(Url.user_id) == user.user_id))
    session.delete(user)
    session.commit()
