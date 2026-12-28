"""
Script Name : urls.py
Description : Routers for short urls creation & retrieval
Author      : @tonybnya
"""

import csv
import io
import ipaddress
import logging
import json
import secrets
import socket
import string
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from html.parser import HTMLParser
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request, Response, status
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, select

from cache import delete_cached, get_cached, set_cached
from database import SessionDep
from models import Url, User, snapshot_deleted_url, snapshot_expired_url
from routers.auth import GUEST_USERNAME, CurrentUser, OptionalCurrentUser, limiter
from schemas import UrlCreate, UrlPage, UrlPreview, UrlPreviewRequest, UrlRead
from security import DUMMY_PASSWORD_HASH

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/urls", tags=["urls"])

MAX_PREVIEW_BYTES = 512 * 1024
PREVIEW_TIMEOUT_SECONDS = 5
BOT_BLOCKED_STATUSES = {401, 403, 405, 429}
TAG_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("shopping", ("shop", "store", "cart", "checkout", "buy", "price", "sale", "deal")),
    ("travel", ("travel", "flight", "hotel", "booking", "trip", "vacation", "tour")),
    ("docs", ("docs", "documentation", "guide", "manual", "wiki", "tutorial")),
    ("video", ("youtube", "vimeo", "video", "watch")),
    ("social", ("twitter", "instagram", "linkedin", "facebook", "tiktok", "reddit")),
    ("finance", ("bank", "finance", "pay", "payment", "invoice", "pricing")),
    ("news", ("news", "blog", "article", "magazine")),
]

ALPHABET = string.ascii_letters + string.digits
RESERVED_ALIASES = {"health", "assets", "export"}
MAX_CODE_ATTEMPTS = 5
LONG_URL_CACHE_TTL_SECONDS = 60 * 60 * 24
# Guest links are disposable: capped at this lifetime, no custom aliases.
GUEST_MAX_AGE = timedelta(hours=24)


def get_guest_user(session: Session) -> User:
    """Fetch (creating on first use) the shared owner of guest urls."""
    guest = session.scalars(
        select(User).where(col(User.username) == GUEST_USERNAME)
    ).first()
    if guest is not None:
        return guest
    guest = User(username=GUEST_USERNAME, password_hash=DUMMY_PASSWORD_HASH)
    session.add(guest)
    try:
        session.commit()
    except IntegrityError:
        # A concurrent create won the race; use its row.
        session.rollback()
        guest = session.scalars(
            select(User).where(col(User.username) == GUEST_USERNAME)
        ).first()
        assert guest is not None
        return guest
    session.refresh(guest)
    return guest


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


class _PreviewParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.in_title = False
        self.meta: dict[str, str] = {}

    def handle_starttag(self, tag: str, attrs) -> None:
        attributes = dict(attrs)
        if tag == "title":
            self.in_title = True
        elif tag == "meta":
            key = (attributes.get("property") or attributes.get("name") or "").lower()
            content = (attributes.get("content") or "").strip()
            if key in {"og:title", "og:description", "description"} and content:
                self.meta[key] = content

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)


def _clean_text(value: str) -> str:
    return " ".join(value.split())


_STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "by",
    "com",
    "default",
    "for",
    "from",
    "html",
    "htm",
    "in",
    "index",
    "io",
    "is",
    "net",
    "of",
    "on",
    "org",
    "php",
    "the",
    "to",
    "with",
    "www",
}


def _fit_alias(base: str, extra: str) -> str:
    fitted = base
    index = 0
    while len(fitted) < 6 and extra:
        fitted += extra[index % len(extra)]
        index += 1
    while len(fitted) < 6:
        fitted += "1"
    return fitted[:6]


def generate_alias_suggestions(
    url: str,
    title: str,
    taken_lower: frozenset[str] | set[str] = frozenset(),
    limit: int = 3,
) -> list[str]:
    import re

    parsed = urllib.parse.urlparse(url)
    host_words = [
        word
        for word in re.findall(r"[a-z0-9]+", parsed.netloc.lower())
        if word not in _STOPWORDS and len(word) >= 2
    ]
    path_words = [
        word
        for word in re.findall(r"[a-z0-9]+", parsed.path.lower())
        if word not in _STOPWORDS and len(word) >= 2
    ]
    title_words = [
        word
        for word in re.findall(r"[a-z0-9]+", title.lower())
        if word not in _STOPWORDS and len(word) >= 2
    ]
    words = title_words + path_words + host_words
    if not words:
        return []

    joined = "".join(words)
    longest = max(words, key=len)
    host_stem = host_words[0] if host_words else ""
    bases = [
        "".join(words[:2]),
        longest,
        "".join(words[:3]),
        host_stem,
        words[0],
    ]

    suggestions: list[str] = []
    seen: set[str] = set()
    for base in bases:
        if not base:
            continue
        candidate = _fit_alias(base[:6] if len(base) > 6 else base, joined)
        if (
            candidate in seen
            or candidate in RESERVED_ALIASES
            or candidate.lower() in taken_lower
        ):
            continue
        seen.add(candidate)
        suggestions.append(candidate)
        if len(suggestions) >= limit:
            break
    return suggestions


def classify_tags(url: str, title: str, description: str) -> list[str]:
    haystack = f"{url} {title} {description}".lower()
    scored = []
    for index, (tag, keywords) in enumerate(TAG_KEYWORDS):
        score = sum(1 for keyword in keywords if keyword in haystack)
        if score:
            scored.append((-score, index, tag))
    scored.sort()
    return [tag for _, _, tag in scored[:3]]


def extract_preview(html: str, url: str = "") -> dict:
    parser = _PreviewParser()
    try:
        parser.feed(html)
    except Exception as exc:
        logger.debug("Preview parse failed (%s)", exc.__class__.__name__)
    title = _clean_text(parser.meta.get("og:title") or "".join(parser.title_parts))[
        :100
    ]
    description = _clean_text(
        parser.meta.get("og:description") or parser.meta.get("description", "")
    )[:300]
    return {
        "title": title or None,
        "description": description or None,
        "tags": classify_tags(url, title, description),
    }


def _assert_public_url(url: str) -> None:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="URL must be an http(s) URL",
        )
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    try:
        infos = socket.getaddrinfo(parsed.hostname, port, proto=socket.IPPROTO_TCP)
    except OSError:
        return
    for info in infos:
        if not ipaddress.ip_address(info[4][0]).is_global:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="URL is not allowed",
            )


class _GuardedRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _assert_public_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open_url(url: str):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "ShortliPreview/1.0", "Accept": "text/html"},
    )
    opener = urllib.request.build_opener(_GuardedRedirect())
    return opener.open(request, timeout=PREVIEW_TIMEOUT_SECONDS)


def fetch_url_text(url: str) -> tuple[str, int]:
    with _open_url(url) as response:
        if response.headers.get_content_type() not in {
            "text/html",
            "application/xhtml+xml",
        }:
            raise ValueError("not an HTML page")
        raw = response.read(MAX_PREVIEW_BYTES + 1)
        status = response.status
    return raw[:MAX_PREVIEW_BYTES].decode("utf-8", errors="replace"), status


def _broken_url() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail="Long URL is unreachable or broken",
    )


def check_url_reachable(url: str) -> None:
    _assert_public_url(url)
    try:
        with _open_url(url) as response:
            http_status = response.status
    except HTTPException:
        raise
    except urllib.error.HTTPError as error:
        http_status = error.code
    except Exception:
        raise _broken_url()
    if http_status >= 400 and http_status not in BOT_BLOCKED_STATUSES:
        raise _broken_url()


@router.post("/preview", response_model=UrlPreview)
@limiter.limit("20/minute")
def preview_url(
    request: Request,
    data: UrlPreviewRequest,
    user: OptionalCurrentUser,
    session: SessionDep,
) -> UrlPreview:
    url = str(data.url)
    _assert_public_url(url)
    try:
        html, http_status = fetch_url_text(url)
    except HTTPException:
        raise
    except urllib.error.HTTPError as error:
        return UrlPreview(
            reachable=error.code < 400 or error.code in BOT_BLOCKED_STATUSES,
            http_status=error.code,
        )
    except Exception:
        return UrlPreview(reachable=False)
    preview = extract_preview(html, url)
    preview["reachable"] = True
    preview["http_status"] = http_status
    pool = generate_alias_suggestions(url, preview["title"] or "", limit=10)
    if pool:
        taken = {
            code.lower()
            for code in session.scalars(
                select(Url.short_code).where(func.lower(col(Url.short_code)).in_(pool))
            ).all()
        }
        preview["alias_suggestions"] = [
            code for code in pool if code.lower() not in taken
        ][:3]
    return UrlPreview(**preview)


@router.post("", response_model=UrlRead, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
def create_url(
    request: Request,
    url_data: UrlCreate,
    user: OptionalCurrentUser,
    session: SessionDep,
    response: Response,
) -> Url:
    custom_alias = url_data.custom_alias
    is_guest = user is None
    if is_guest and custom_alias is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sign up to use a custom alias",
        )
    # "health", "assets" and "export" collide with root-level routes and
    # paths, so they can never redirect. Reject them (any case) as taken
    # before dedupe, with the same 409 the dashboard displays for taken
    # codes.
    if custom_alias is not None and custom_alias.lower() in RESERVED_ALIASES:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Short code already exists"
        )
    owner = user if user is not None else get_guest_user(session)
    # Guests share one owner, so a resubmit must not rewrite another guest's
    # title; only the first create sets it.
    dedupe_title = None if is_guest else url_data.title
    expires_at = url_data.expires_at
    if is_guest:
        cap = datetime.now(UTC) + GUEST_MAX_AGE
        expires_at = cap if expires_at is None else min(expires_at, cap)
    long_url = str(url_data.long_url)
    url_hash = hash_long_url(long_url)
    cache_key = long_url_cache_key(owner.user_id, long_url)

    # One row per user per destination: re-submitting a known long URL returns
    # the existing short code (200) instead of minting another one, whatever
    # alias or expiry is requested. Expired rows are purged first so they do
    # not block a fresh code. Redis is only a shortcut.
    purge_expired_urls(session, user_id=owner.user_id)

    cached_code = get_cached(cache_key)
    if cached_code is not None:
        cached_url = session.get(Url, cached_code)
        if (
            cached_url is not None
            and cached_url.user_id == owner.user_id
            and cached_url.long_url == long_url
        ):
            response.status_code = status.HTTP_200_OK
            return apply_title(session, cached_url, dedupe_title)

    existing_url = find_user_url(session, owner.user_id, url_hash)
    if existing_url is not None:
        set_cached(cache_key, existing_url.short_code, LONG_URL_CACHE_TTL_SECONDS)
        response.status_code = status.HTTP_200_OK
        return apply_title(session, existing_url, dedupe_title)

    # Only new destinations are probed; resubmits of known URLs returned above.
    check_url_reachable(long_url)

    attempts = 1 if custom_alias else MAX_CODE_ATTEMPTS

    for _ in range(attempts):
        url = Url(
            short_code=custom_alias or generate_short_code(),
            is_custom_alias=custom_alias is not None,
            long_url=long_url,
            url_hash=url_hash,
            title=url_data.title,
            user_id=owner.user_id,
            expires_at=expires_at,
        )
        session.add(url)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            # A concurrent create won the race: the partial unique index
            # rejected this row, so return the winner instead of 409.
            existing_url = find_user_url(session, owner.user_id, url_hash)
            if existing_url is not None:
                response.status_code = status.HTTP_200_OK
                return apply_title(session, existing_url, dedupe_title)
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
