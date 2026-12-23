"""
Script Name : test_auth.py
Description : Auth endpoint tests
Author      : @tonybnya
"""

from datetime import UTC, datetime, timedelta

import jwt
from sqlmodel import Session, select

from database import engine
from models import Url, User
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


def auth_headers(client, username: str = "tony") -> dict[str, str]:
    register(client, username=username)
    token = login(client, username=username).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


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


def test_ko_register_rejects_guest_username(client):
    assert register(client, username="__guest__").status_code == 409


def test_ko_login_rejects_wrong_password(client):
    register(client)
    assert login(client, password="wrongpass").status_code == 401


def test_ko_login_rejects_unknown_user(client):
    assert login(client, username="nobody").status_code == 401


def test_ko_login_verifies_hash_for_unknown_user(client, monkeypatch):
    import routers.auth as auth_module
    from security import DUMMY_PASSWORD_HASH, verify_password

    calls = []

    def counting_verify(password, hashed_password):
        calls.append(hashed_password)
        return verify_password(password, hashed_password)

    monkeypatch.setattr(auth_module, "verify_password", counting_verify)

    assert login(client, username="nobody").status_code == 401
    assert calls == [DUMMY_PASSWORD_HASH]


def test_ko_login_is_rate_limited(client):
    for _ in range(5):
        assert login(client, username="nobody").status_code == 401

    assert login(client, username="nobody").status_code == 429


def change_password(
    client, headers, current_password="secret123", new_password="newsecret123"
):
    return client.post(
        f"{BASE}/change-password",
        json={"current_password": current_password, "new_password": new_password},
        headers=headers,
    )


def test_ok_change_password(client):
    headers = auth_headers(client)

    assert change_password(client, headers).status_code == 204
    assert login(client, password="secret123").status_code == 401
    assert login(client, password="newsecret123").status_code == 200


def test_ko_change_password_wrong_current_password(client):
    headers = auth_headers(client)

    response = change_password(client, headers, current_password="wrongpass")
    assert response.status_code == 401
    assert response.json()["detail"] == "Current password is incorrect"
    # Password is unchanged.
    assert login(client).status_code == 200


def test_ko_change_password_requires_auth(client):
    assert change_password(client, {}).status_code == 401


def test_ko_change_password_rejects_short_new_password(client):
    headers = auth_headers(client)

    assert change_password(client, headers, new_password="short").status_code == 422


def test_ko_change_password_is_rate_limited(client):
    headers = auth_headers(client)

    for _ in range(5):
        assert (
            change_password(client, headers, current_password="wrongpass").status_code
            == 401
        )

    assert (
        change_password(client, headers, current_password="wrongpass").status_code
        == 429
    )


def test_ok_limiter_falls_back_to_memory_when_redis_unreachable():
    from routers.auth import build_limiter

    limiter = build_limiter("redis://127.0.0.1:6399/0")

    assert type(limiter._storage).__name__ == "MemoryStorage"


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


def test_ok_delete_me_removes_user_and_urls(client):
    tony = auth_headers(client, "tony")
    bob = auth_headers(client, "bobby")

    for _ in range(2):
        client.post(
            "/api/v1/urls",
            json={"long_url": "https://example.com/tony"},
            headers=tony,
        )
    client.post(
        "/api/v1/urls",
        json={"long_url": "https://example.com/bob"},
        headers=bob,
    )

    assert client.delete(f"{BASE}/me", headers=tony).status_code == 204
    assert login(client, username="tony").status_code == 401
    assert client.get(f"{BASE}/me", headers=tony).status_code == 401

    with Session(engine) as session:
        users = session.scalars(select(User)).all()
        urls = session.scalars(select(Url)).all()

    assert [user.username for user in users] == ["bobby"]
    assert len(urls) == 1
    assert urls[0].long_url == "https://example.com/bob"


def test_ok_user_delete_cascades_urls(client):
    headers = auth_headers(client)
    client.post(
        "/api/v1/urls",
        json={"long_url": "https://example.com/x"},
        headers=headers,
    )

    with Session(engine) as session:
        user = session.scalars(select(User)).one()
        session.delete(user)
        session.commit()

        assert session.scalars(select(Url)).all() == []
