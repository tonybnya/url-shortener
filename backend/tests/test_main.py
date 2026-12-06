"""
Script Name : test_main.py
Description : App-level middleware tests (CORS)
Author      : @tonybnya
"""


def test_ok_cors_allows_frontend_origin(client):
    response = client.get("/", headers={"Origin": "http://localhost:5173"})

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_ko_cors_rejects_unknown_origin(client):
    response = client.get("/", headers={"Origin": "http://evil.example.com"})

    assert "access-control-allow-origin" not in response.headers
