"""
Script Name : main.py
Description : App entry point
Author      : @tonybnya
"""

import asyncio
import logging
import os
import re
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from slowapi.errors import RateLimitExceeded
from sqlmodel import Session

from app_logging import setup_logging

# Must run before routers.auth import: it builds the limiter at import time
# and logs via logging instead of print.
setup_logging()

from database import SessionDep, create_db_and_tables, engine  # noqa: E402
from routers import admin, auth, urls  # noqa: E402
from routers.auth import limiter  # noqa: E402

logger = logging.getLogger(__name__)

cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://localhost:3000"
    ).split(",")
    if origin.strip()
]


async def purge_expired_loop() -> None:
    while True:
        try:
            with Session(engine) as session:
                urls.purge_expired_urls(session)
        except Exception:
            logger.exception("purge_expired_urls failed")
        await asyncio.sleep(3600)


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    cleanup_task = asyncio.create_task(purge_expired_loop())
    try:
        yield
    finally:
        cleanup_task.cancel()
        await asyncio.gather(cleanup_task, return_exceptions=True)


app = FastAPI(lifespan=lifespan)
app.state.limiter = limiter


async def rate_limit_exceeded_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={"detail": "Too many requests, try again later"},
    )


app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    # Path and status only: never query string, headers, or body.
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("%s %s unhandled error", request.method, request.url.path)
        raise
    duration_ms = (time.perf_counter() - start) * 1000
    log = logger.debug if request.url.path == "/health" else logger.info
    log(
        "%s %s %s %.1fms",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
    )
    return response


prefix: str = "/api/v1"
app.include_router(auth.router, prefix=prefix)
app.include_router(urls.router, prefix=prefix)
app.include_router(admin.router, prefix=prefix)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/{short_code}", response_model=None)
def short_code_redirect(
    short_code: str, request: Request, session: SessionDep
) -> RedirectResponse | FileResponse:
    # Single-segment paths that are not short codes (SPA deep links like
    # /dashboard) fall through to the frontend instead of 404ing here.
    if not re.fullmatch(r"[A-Za-z0-9_-]{6}", short_code):
        dist = Path(__file__).resolve().parent / "dist"
        candidate = dist / short_code
        if (
            "/" not in short_code
            and "\\" not in short_code
            and short_code not in {".", ".."}
            and candidate.resolve().is_relative_to(dist.resolve())
            and candidate.is_file()
        ):
            return FileResponse(candidate)
        index = dist / "index.html"
        if "text/html" in request.headers.get("accept", "") and index.exists():
            return FileResponse(index)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Short URL not found"
        )
    target = urls.redirect_target(session, short_code)
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Short URL not found"
        )
    return RedirectResponse(target)


# Low-priority: API routes win, then static files, then index.html for SPA
# deep links. Requires a built frontend in backend/dist (see frontend build).
app.frontend("/", directory=Path(__file__).resolve().parent / "dist")
