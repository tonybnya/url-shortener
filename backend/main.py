"""
Script Name : main.py
Description : App entry point
Author      : @tonybnya
"""

from fastapi import FastAPI

app = FastAPI()
app.root_path = "/api/v1"


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/")
async def root():
    return {"message": "Hello, from URL Shortener API"}
