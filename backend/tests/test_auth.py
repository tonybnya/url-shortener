"""
Script Name : test_auth.py
Description : Auth endpoint tests
Author      : @tonybnya
"""

from datetime import UTC, datetime, timedelta

import jwt

from security import JWT_ALGORITHM, JWT_SECRET

BASE = "/api/v1/auth"


def register(client, username: str = "tony", password: str = "secret123"):
    return client.post(
        f"{BASE}/register", json={"username": username, "password": password}
    )


def login(client, username: str = "tony", password: str = "secret123"):
    return client.post(
        f"{BASE}/login", json={"username": username, "password": password}
    )


def test_ok_register_login_and_me(client):
    response = register(client)
    assert response.status_code == 201
    assert "password_hash" not in response.json()

    response = login(client)
    assert response.status_code == 200
    token = response.json()["access_token"]

    response = client.get(f"{BASE}/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["username"] == "tony"


def test_ok_me_returns_current_user(client):
    body = {"username": "tony", "password": "secret123"}
    client.post(f"{BASE}/register", json=body)
    token = client.post(f"{BASE}/login", json=body).json()["access_token"]

    response = client.get(f"{BASE}/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json()["username"] == "tony"


def test_ko_register_rejects_duplicate_username(client):
    assert register(client).status_code == 201
    assert register(client).status_code == 409


def test_ko_login_rejects_wrong_password(client):
    register(client)
    assert login(client, password="wrongpass").status_code == 401


def test_ko_login_rejects_unknown_user(client):
    assert login(client, username="nobody").status_code == 401


def test_ko_me_requires_valid_token(client):
    assert client.get(f"{BASE}/me").status_code == 401
    response = client.get(f"{BASE}/me", headers={"Authorization": "Bearer not-a-token"})
    assert response.status_code == 401


def test_ko_me_rejects_expired_token(client):
    body = {"username": "tony", "password": "secret123"}
    client.post(f"{BASE}/register", json=body)
    login_body = client.post(f"{BASE}/login", json=body).json()

    expired = jwt.encode(
        {
            "sub": login_body["user"]["user_id"],
            "exp": datetime.now(UTC) - timedelta(minutes=1),
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )

    response = client.get(f"{BASE}/me", headers={"Authorization": f"Bearer {expired}"})
    assert response.status_code == 401


def test_ko_register_rejects_short_password(client):
    assert register(client, password="short").status_code == 422
