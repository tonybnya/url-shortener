"""
Script Name : main.py
Description : App entry point
Author      : @tonybnya
"""

from fastapi import FastAPI

from routers import auth

app = FastAPI()
app.root_path = "/api/v1"
app.include_router(auth.router)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/")
async def root():
    return {"message": "Hello, from URL Shortener API"}
