"""
Script Name : test_export.py
Description : CSV/JSON export endpoint tests
Author      : @tonybnya
"""

import csv
import io
import json
import re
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


def test_user_export_json_contains_only_own_urls(client):
    tony = auth_headers(client)
    bob = auth_headers(client, "bobby")
    create_url(client, tony, title="Mine")
    create_url(client, bob, long_url="https://example.com/bobs", title="Bobs")

    response = client.get(f"{BASE}/urls/export-data", headers=tony)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    assert "attachment" in response.headers["content-disposition"]
    data = response.json()
    assert len(data) == 1
    assert data[0]["title"] == "Mine"


def test_user_export_csv_contains_only_own_urls(client):
    tony = auth_headers(client)
    bob = auth_headers(client, "bobby")
    create_url(client, tony, title="Mine", custom_alias="mine99")
    create_url(client, bob, long_url="https://example.com/bobs", title="Bobs")

    response = client.get(
        f"{BASE}/urls/export-data", params={"format": "csv"}, headers=tony
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert re.search(
        r"-\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}\.csv",
        response.headers["content-disposition"],
    )
    rows = list(csv.DictReader(io.StringIO(response.text)))
    assert len(rows) == 1
    assert rows[0]["title"] == "Mine"
    assert rows[0]["short_code"] == "mine99"
    assert rows[0]["is_custom_alias"] in {"True", "true"}


def test_user_export_requires_auth(client):
    assert client.get(f"{BASE}/urls/export-data").status_code == 401


def test_user_export_rejects_unknown_format(client):
    headers = auth_headers(client)
    response = client.get(
        f"{BASE}/urls/export-data", params={"format": "xml"}, headers=headers
    )
    assert response.status_code == 422


def test_admin_export_json_contains_all_sections(client, monkeypatch):
    monkeypatch.setenv("ADMIN_USERNAME", "tony")
    tony = auth_headers(client)
    bob = auth_headers(client, "bobby")
    created = create_url(client, bob, long_url="https://example.com/gone").json()
    client.delete(f"{BASE}/urls/{created['short_code']}", headers=bob)
    create_url(client, tony, title="Alive")

    response = client.get(f"{BASE}/admin/export-data", headers=tony)

    assert response.status_code == 200
    data = response.json()
    assert {u["username"] for u in data["users"]} == {"tony", "bobby"}
    assert all("password" not in u for u in data["users"])
    assert [u["title"] for u in data["urls"]] == ["Alive"]
    assert data["urls"][0]["username"] == "tony"
    assert data["deleted_urls"][0]["short_code"] == created["short_code"]
    assert data["expired_urls"] == []


def test_admin_export_csv_includes_username(client, monkeypatch):
    monkeypatch.setenv("ADMIN_USERNAME", "tony")
    tony = auth_headers(client)
    bob = auth_headers(client, "bobby")
    create_url(client, bob, long_url="https://example.com/bobs", title="Bobs")

    response = client.get(
        f"{BASE}/admin/export-data", params={"format": "csv"}, headers=tony
    )

    assert response.status_code == 200
    rows = list(csv.DictReader(io.StringIO(response.text)))
    assert len(rows) == 1
    assert rows[0]["username"] == "bobby"
    assert rows[0]["title"] == "Bobs"


def test_admin_export_forbidden_for_regular_user(client, monkeypatch):
    monkeypatch.setenv("ADMIN_USERNAME", "someoneelse")
    headers = auth_headers(client)
    assert client.get(f"{BASE}/admin/export-data", headers=headers).status_code == 403


def test_admin_export_includes_expired_urls(client, monkeypatch):
    from sqlmodel import Session

    from database import engine
    from models import Url

    monkeypatch.setenv("ADMIN_USERNAME", "tony")
    headers = auth_headers(client)
    expires_at = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    code = create_url(client, headers, expires_at=expires_at).json()["short_code"]
    with Session(engine) as session:
        url = session.get(Url, code)
        url.expires_at = datetime.now(UTC) - timedelta(hours=1)
        session.commit()

    data = client.get(f"{BASE}/admin/export-data", headers=headers).json()
    assert [e["short_code"] for e in data["expired_urls"]] == [code]
    assert data["urls"] == []
    assert json.loads(json.dumps(data)) == data


def test_admin_export_includes_deleted_users(client, monkeypatch):
    from sqlmodel import Session, select

    from database import engine
    from models import DeletedUser

    monkeypatch.setenv("ADMIN_USERNAME", "tony")
    admin = auth_headers(client)
    victim_headers = auth_headers(client, "goneuser")
    assert client.delete(f"{BASE}/auth/me", headers=victim_headers).status_code == 204

    data = client.get(f"{BASE}/admin/export-data", headers=admin).json()

    assert len(data["deleted_users"]) == 1
    assert data["deleted_users"][0]["username"] == "goneuser"
    with Session(engine) as session:
        assert len(session.scalars(select(DeletedUser)).all()) == 1
