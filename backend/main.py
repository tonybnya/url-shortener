"""
Script Name : main.py
Description : App entry point
Author      : @tonybnya
"""

import asyncio
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from sqlmodel import Session

from database import create_db_and_tables, engine
from routers import admin, auth, urls
from routers.auth import limiter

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
            pass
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
        content={"detail": "Too many login attempts, try again later"},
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
prefix: str = "/api/v1"
app.include_router(auth.router, prefix=prefix)
app.include_router(urls.router, prefix=prefix)
app.include_router(admin.router, prefix=prefix)


@app.get("/health")
async def health():
    return {"status": "ok"}


# Low-priority: API routes win, then static files, then index.html for SPA
# deep links. Requires a built frontend in backend/dist (see frontend build).
app.frontend("/", directory=Path(__file__).resolve().parent / "dist")
