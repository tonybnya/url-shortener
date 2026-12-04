"""
Script Name : main.py
Description : App entry point
Author      : @tonybnya
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from database import create_db_and_tables
from routers import auth, urls


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield


app = FastAPI(lifespan=lifespan)
prefix: str = "/api/v1"
app.include_router(auth.router, prefix=prefix)
app.include_router(urls.router, prefix=prefix)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/")
async def root():
    return {"message": "Hello, from URL Shortener API"}
