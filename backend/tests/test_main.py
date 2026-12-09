"""
Script Name : test_main.py
Description : App-level middleware tests (CORS) and frontend serving
Author      : @tonybnya
"""

from pathlib import Path

import pytest


def test_ok_cors_allows_frontend_origin(client):
    response = client.get("/health", headers={"Origin": "http://localhost:5173"})

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_ko_cors_rejects_unknown_origin(client):
    response = client.get("/health", headers={"Origin": "http://evil.example.com"})

    assert "access-control-allow-origin" not in response.headers


def test_root_no_longer_returns_api_json(client):
    # app.frontend owns "/" now; a normal route here would shadow the SPA.
    response = client.get("/")

    assert "Hello, from URL Shortener API" not in response.text


def test_root_serves_spa_when_frontend_is_built(client):
    dist_index = Path(__file__).resolve().parents[1] / "dist" / "index.html"
    if not dist_index.is_file():
        pytest.skip("frontend build is not present")

    response = client.get("/", headers={"Accept": "text/html"})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
