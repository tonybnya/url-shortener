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


def _admin(client, monkeypatch):
    monkeypatch.setenv("ADMIN_USERNAME", "tony")
    return auth_headers(client)


def test_delete_records_snapshot_for_admin_stats(client, monkeypatch):
    headers = _admin(client, monkeypatch)
    created = create_url(
        client,
        headers,
        title="Doomed link",
        long_url="https://example.com/doomed",
        custom_alias="doomed",
    ).json()

    response = client.delete(f"{BASE}/urls/{created['short_code']}", headers=headers)
    assert response.status_code == 204

    stats = client.get(f"{BASE}/admin/stats", headers=headers).json()
    assert stats["total_links"] == 0
    assert stats["deleted_links_total"] == 1
    assert stats["deleted_links_last_7_days"] == 1
    deletion = stats["recent_deletions"][0]
    assert deletion["short_code"] == "doomed"
    assert deletion["title"] == "Doomed link"
    assert deletion["long_url"] == "https://example.com/doomed"
    assert deletion["username"] == "tony"
    assert deletion["was_custom_alias"] is True
    assert deletion["url_created_at"] == created["created_at"]


def test_account_deletion_records_its_urls(client, monkeypatch):
    headers = _admin(client, monkeypatch)
    create_url(client, headers, long_url="https://example.com/one")
    create_url(client, headers, long_url="https://example.com/two")

    assert client.delete(f"{BASE}/auth/me", headers=headers).status_code == 204

    # Log back in as a fresh user is impossible (account gone), so check via
    # a second admin-capable account created before deletion would be needed;
    # instead assert through a new admin user.
    monkeypatch.setenv("ADMIN_USERNAME", "admin2")
    admin = auth_headers(client, "admin2")
    stats = client.get(f"{BASE}/admin/stats", headers=admin).json()
    assert stats["deleted_links_total"] == 2
    assert {d["username"] for d in stats["recent_deletions"]} == {"tony"}


def test_admin_stats_daily_series(client, monkeypatch):
    headers = _admin(client, monkeypatch)
    create_url(client, headers)
    created = create_url(client, headers, long_url="https://example.com/gone").json()
    client.delete(f"{BASE}/urls/{created['short_code']}", headers=headers)

    stats = client.get(f"{BASE}/admin/stats", headers=headers).json()

    assert len(stats["links_by_day"]) == 14
    assert len(stats["deletions_by_day"]) == 14
    assert stats["links_by_day"][-1]["count"] == 2
    assert stats["deletions_by_day"][-1]["count"] == 1
    assert sum(day["count"] for day in stats["links_by_day"]) == 2
    dates = [day["date"] for day in stats["links_by_day"]]
    assert dates == sorted(dates)


def _backdate_expiry(short_code):
    from sqlmodel import Session

    from database import engine
    from models import Url

    with Session(engine) as session:
        url = session.get(Url, short_code)
        url.expires_at = datetime.now(UTC) - timedelta(hours=1)
        session.commit()


def test_expired_url_increments_expired_counter(client, monkeypatch):
    headers = _admin(client, monkeypatch)
    expires_at = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    code = create_url(client, headers, expires_at=expires_at).json()["short_code"]
    _backdate_expiry(code)

    stats = client.get(f"{BASE}/admin/stats", headers=headers).json()

    assert stats["total_links"] == 0
    assert stats["expiring_links"] == 0
    assert stats["expired_links_total"] == 1
    assert stats["expired_links_last_7_days"] == 1

    again = client.get(f"{BASE}/admin/stats", headers=headers).json()
    assert again["expired_links_total"] == 1


def test_url_expired_via_redirect_is_recorded_once(client, monkeypatch):
    headers = _admin(client, monkeypatch)
    expires_at = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    code = create_url(client, headers, expires_at=expires_at).json()["short_code"]
    _backdate_expiry(code)

    assert client.get(f"/{code}", follow_redirects=False).status_code == 404

    stats = client.get(f"{BASE}/admin/stats", headers=headers).json()
    assert stats["expired_links_total"] == 1


def test_admin_stats_expirations_series(client, monkeypatch):
    headers = _admin(client, monkeypatch)
    expires_at = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    code = create_url(client, headers, expires_at=expires_at).json()["short_code"]
    _backdate_expiry(code)

    stats = client.get(f"{BASE}/admin/stats", headers=headers).json()

    assert len(stats["expirations_by_day"]) == 14
    assert stats["expirations_by_day"][-1]["count"] == 1
    assert sum(day["count"] for day in stats["expirations_by_day"]) == 1


def test_account_deletion_records_deleted_user_snapshot(client, monkeypatch):
    admin = _admin(client, monkeypatch)
    victim_headers = auth_headers(client, "victim")
    victim = client.get(f"{BASE}/auth/me", headers=victim_headers).json()
    create_url(client, victim_headers, long_url="https://example.com/victim")

    assert client.delete(f"{BASE}/auth/me", headers=victim_headers).status_code == 204

    stats = client.get(f"{BASE}/admin/stats", headers=admin).json()
    assert stats["total_users"] == 1
    assert stats["deleted_users_total"] == 1
    assert stats["deleted_users_last_7_days"] == 1
    assert stats["user_deletions_by_day"][-1]["count"] == 1
    deletion = stats["recent_user_deletions"][0]
    assert deletion["username"] == "victim"
    assert deletion["user_created_at"] == victim["created_at"]
    assert deletion["deleted_at"]


def test_recreated_username_after_deletion_has_separate_snapshot(client, monkeypatch):
    admin = _admin(client, monkeypatch)
    victim_headers = auth_headers(client, "victim")
    assert client.delete(f"{BASE}/auth/me", headers=victim_headers).status_code == 204

    auth_headers(client, "victim")

    stats = client.get(f"{BASE}/admin/stats", headers=admin).json()
    assert stats["total_users"] == 2
    assert stats["deleted_users_total"] == 1
    assert [d["username"] for d in stats["recent_user_deletions"]] == ["victim"]
