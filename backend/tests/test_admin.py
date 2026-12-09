"""
Script Name : test_admin.py
Description : Admin analytics endpoint tests
Author      : @tonybnya
"""

from datetime import UTC, datetime, timedelta

BASE = "/api/v1"


def auth_headers(client, username: str = "tony") -> dict[str, str]:
    credentials = {"username": username, "password": "secret123"}
    client.post(f"{BASE}/auth/register", json=credentials)
    response = client.post(f"{BASE}/auth/login", json=credentials)
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def create_url(client, headers, **kwargs):
    body = {"long_url": "https://example.com/page", **kwargs}
    return client.post(f"{BASE}/urls", json=body, headers=headers)


def test_admin_stats_requires_auth(client):
    assert client.get(f"{BASE}/admin/stats").status_code == 401


def test_admin_stats_forbidden_for_regular_user(client, monkeypatch):
    monkeypatch.setenv("ADMIN_USERNAME", "someoneelse")
    headers = auth_headers(client)

    assert client.get(f"{BASE}/admin/stats", headers=headers).status_code == 403


def test_me_reports_is_admin(client, monkeypatch):
    monkeypatch.setenv("ADMIN_USERNAME", "tony")
    tony = auth_headers(client)
    bob = auth_headers(client, "bobby")

    assert client.get(f"{BASE}/auth/me", headers=tony).json()["is_admin"] is True
    assert client.get(f"{BASE}/auth/me", headers=bob).json()["is_admin"] is False


def test_admin_stats_returns_global_counts(client, monkeypatch):
    monkeypatch.setenv("ADMIN_USERNAME", "tony")
    tony = auth_headers(client)
    bob = auth_headers(client, "bobby")

    create_url(client, tony)
    create_url(
        client,
        tony,
        long_url="https://example.com/promo-page",
        custom_alias="promo1",
    )
    expires_at = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    create_url(
        client,
        tony,
        long_url="https://example.com/expiring",
        expires_at=expires_at,
    )
    bob_code = create_url(client, bob, long_url="https://example.com/bob-page").json()[
        "short_code"
    ]

    response = client.get(f"{BASE}/admin/stats", headers=tony)

    assert response.status_code == 200
    stats = response.json()
    assert stats["total_users"] == 2
    assert stats["total_links"] == 4
    assert stats["custom_alias_links"] == 1
    assert stats["expiring_links"] == 1
    assert stats["links_last_7_days"] == 4
    assert stats["users_last_7_days"] == 2
    assert stats["top_users"][0] == {"username": "tony", "link_count": 3}
    assert stats["recent_links"][0]["short_code"] == bob_code
    assert stats["recent_links"][0]["username"] == "bobby"
