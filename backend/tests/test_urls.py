"""
Script Name : test_urls.py
Description : URL endpoint tests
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


def fake_cache(monkeypatch):
    store = {}
    monkeypatch.setattr("routers.urls.get_cached", lambda key: store.get(key))
    monkeypatch.setattr(
        "routers.urls.set_cached",
        lambda key, value, ttl=None: store.__setitem__(key, value),
    )
    monkeypatch.setattr("routers.urls.delete_cached", lambda key: store.pop(key, None))
    return store


def test_create_short_url(client):
    headers = auth_headers(client)
    response = create_url(client, headers)

    assert response.status_code == 201
    body = response.json()
    assert len(body["short_code"]) == 6
    assert body["is_custom_alias"] is False
    assert body["long_url"] == "https://example.com/page"


def test_create_short_url_with_title(client):
    headers = auth_headers(client)
    response = create_url(client, headers, title="  My Page  ")

    assert response.status_code == 201
    assert response.json()["title"] == "My Page"

    listed = client.get(f"{BASE}/urls", headers=headers)
    assert listed.json()["items"][0]["title"] == "My Page"


def test_create_short_url_title_defaults_to_None(client):
    headers = auth_headers(client)
    response = create_url(client, headers)

    assert response.status_code == 201
    assert response.json()["title"] is None


def test_create_short_url_blank_title_becomes_None(client):
    headers = auth_headers(client)
    response = create_url(client, headers, title="   ")

    assert response.status_code == 201
    assert response.json()["title"] is None


def test_create_short_url_rejects_title_over_100_chars(client):
    headers = auth_headers(client)
    response = create_url(client, headers, title="x" * 101)

    assert response.status_code == 422


def test_short_url_redirects(client):
    headers = auth_headers(client)
    short_code = create_url(client, headers).json()["short_code"]

    response = client.get(f"/{short_code}", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "https://example.com/page"


def test_custom_alias_is_used_and_unique(client):
    headers = auth_headers(client)
    response = create_url(client, headers, custom_alias="promo1")
    assert response.status_code == 201
    assert response.json()["short_code"] == "promo1"
    assert response.json()["is_custom_alias"] is True

    assert (
        create_url(
            client,
            headers,
            long_url="https://example.com/another-page",
            custom_alias="promo1",
        ).status_code
        == 409
    )


def test_expired_url_returns_404(client):
    headers = auth_headers(client)
    expires_at = (datetime.now(UTC) - timedelta(minutes=1)).isoformat()
    short_code = create_url(client, headers, expires_at=expires_at).json()["short_code"]

    assert client.get(f"/{short_code}", follow_redirects=False).status_code == 404


def test_short_code_stops_redirecting_once_expiry_passes(client):
    from sqlmodel import Session

    from database import engine
    from models import Url

    headers = auth_headers(client)
    expires_at = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
    created = create_url(client, headers, expires_at=expires_at).json()
    short_code = created["short_code"]

    assert created["expires_at"] is not None
    before = client.get(f"/{short_code}", follow_redirects=False)
    assert before.status_code == 307
    assert before.headers["location"] == "https://example.com/page"

    with Session(engine) as session:
        url = session.get(Url, short_code)
        url.expires_at = datetime.now(UTC) - timedelta(minutes=1)
        session.commit()

    after = client.get(f"/{short_code}", follow_redirects=False)
    assert after.status_code == 404


def test_expired_redirect_deletes_row(client):
    from sqlmodel import Session

    from database import engine
    from models import Url

    headers = auth_headers(client)
    expires_at = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
    short_code = create_url(client, headers, expires_at=expires_at).json()["short_code"]

    with Session(engine) as session:
        url = session.get(Url, short_code)
        url.expires_at = datetime.now(UTC) - timedelta(minutes=1)
        session.commit()

    response = client.get(f"/{short_code}", follow_redirects=False)
    assert response.status_code == 404

    with Session(engine) as session:
        assert session.get(Url, short_code) is None


def test_list_purges_expired_rows(client):
    from sqlmodel import Session

    from database import engine
    from models import Url

    headers = auth_headers(client)
    expires_at = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
    expired_code = create_url(client, headers, expires_at=expires_at).json()[
        "short_code"
    ]
    live_code = create_url(
        client, headers, long_url="https://example.com/live-page"
    ).json()["short_code"]

    with Session(engine) as session:
        url = session.get(Url, expired_code)
        url.expires_at = datetime.now(UTC) - timedelta(minutes=1)
        session.commit()

    response = client.get(f"{BASE}/urls", headers=headers)
    assert [u["short_code"] for u in response.json()["items"]] == [live_code]

    with Session(engine) as session:
        assert session.get(Url, expired_code) is None
        assert session.get(Url, live_code) is not None


def test_purge_expired_urls_removes_only_expired(client):
    from sqlmodel import Session

    from database import engine
    from models import Url
    from routers.urls import purge_expired_urls

    headers = auth_headers(client)
    create_url(client, headers)
    expires_at = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
    expired_code = create_url(client, headers, expires_at=expires_at).json()[
        "short_code"
    ]

    with Session(engine) as session:
        url = session.get(Url, expired_code)
        url.expires_at = datetime.now(UTC) - timedelta(minutes=1)
        session.commit()

    with Session(engine) as session:
        removed = purge_expired_urls(session)

    assert removed == 1
    with Session(engine) as session:
        assert session.get(Url, expired_code) is None


def test_list_returns_only_own_urls(client):
    tony = auth_headers(client, "tony")
    bob = auth_headers(client, "bobby")
    create_url(client, tony, long_url="https://example.com/tony-1")
    create_url(client, bob, long_url="https://example.com/bob-1")
    create_url(client, tony, long_url="https://example.com/tony-2")

    response = client.get(f"{BASE}/urls", headers=tony)

    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert len(response.json()["items"]) == 2


def test_create_same_long_url_twice_returns_same_short_code(client, monkeypatch):
    store = fake_cache(monkeypatch)
    headers = auth_headers(client)

    first = create_url(client, headers)
    second = create_url(client, headers)

    assert first.status_code == 201
    assert second.status_code == 200
    assert second.json()["short_code"] == first.json()["short_code"]
    assert len(store) == 1

    listed = client.get(f"{BASE}/urls", headers=headers)
    assert listed.json()["total"] == 1


def test_repeat_standard_submission_updates_title(client):
    headers = auth_headers(client)
    first = create_url(client, headers, title="Old title")
    second = create_url(client, headers, title="New title")

    assert second.status_code == 200
    assert second.json()["short_code"] == first.json()["short_code"]
    assert second.json()["title"] == "New title"

    listed = client.get(f"{BASE}/urls", headers=headers)
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["title"] == "New title"


def test_plain_create_after_custom_alias_reuses_the_alias(client):
    headers = auth_headers(client)
    alias = create_url(client, headers, custom_alias="promo1")

    plain = create_url(client, headers)

    assert plain.status_code == 200
    assert plain.json()["short_code"] == alias.json()["short_code"]
    assert plain.json()["is_custom_alias"] is True


def test_alias_and_expiry_requests_reuse_the_existing_code(client):
    headers = auth_headers(client)
    standard = create_url(client, headers)
    expires_at = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    expiring = create_url(client, headers, expires_at=expires_at)
    alias = create_url(client, headers, custom_alias="promo1")

    code = standard.json()["short_code"]
    assert expiring.status_code == 200
    assert alias.status_code == 200
    assert {expiring.json()["short_code"], alias.json()["short_code"]} == {code}
    assert expiring.json()["expires_at"] is None

    listed = client.get(f"{BASE}/urls", headers=headers)
    assert listed.json()["total"] == 1
    assert client.get(f"{BASE}/urls/promo1", follow_redirects=False).status_code == 405


def test_expired_link_does_not_block_a_new_code(client):
    from uuid import UUID

    from sqlmodel import Session

    from database import engine
    from models import Url

    headers = auth_headers(client)
    first = create_url(client, headers).json()

    with Session(engine) as session:
        url = session.get(Url, first["short_code"])
        url.expires_at = datetime.now(UTC) - timedelta(minutes=1)
        session.commit()

    second = create_url(client, headers)

    assert second.status_code == 201
    assert second.json()["short_code"] != first["short_code"]

    with Session(engine) as session:
        assert session.get(Url, first["short_code"]) is None
        assert session.get(Url, second.json()["short_code"]).user_id == UUID(
            first["user_id"]
        )


def test_standard_duplicate_row_violates_unique_constraint(client):
    import pytest
    from hashlib import sha256
    from uuid import UUID

    from sqlalchemy.exc import IntegrityError
    from sqlmodel import Session

    from database import engine
    from models import Url

    headers = auth_headers(client)
    first = create_url(client, headers).json()

    with Session(engine) as session:
        session.add(
            Url(
                short_code="zzzz99",
                is_custom_alias=False,
                long_url=first["long_url"],
                url_hash=sha256(first["long_url"].encode("utf-8")).hexdigest(),
                user_id=UUID(first["user_id"]),
            )
        )
        with pytest.raises(IntegrityError):
            session.commit()


def test_create_same_long_url_for_different_users_gets_own_codes(client):
    tony = auth_headers(client, "tony")
    bob = auth_headers(client, "bobby")

    tony_code = create_url(client, tony).json()["short_code"]
    bob_code = create_url(client, bob).json()["short_code"]

    assert tony_code != bob_code
    assert client.get(f"{BASE}/urls", headers=tony).json()["total"] == 1
    assert client.get(f"{BASE}/urls", headers=bob).json()["total"] == 1


def test_list_paginates_with_limit_and_offset(client):
    headers = auth_headers(client)
    for index in range(3):
        create_url(client, headers, long_url=f"https://example.com/page-{index}")

    first = client.get(f"{BASE}/urls", params={"limit": 2}, headers=headers).json()
    second = client.get(
        f"{BASE}/urls", params={"limit": 2, "offset": 2}, headers=headers
    ).json()

    assert first["total"] == 3
    assert len(first["items"]) == 2
    assert second["total"] == 3
    assert len(second["items"]) == 1
    assert not {item["short_code"] for item in first["items"]} & {
        item["short_code"] for item in second["items"]
    }


def test_guest_create_short_url_with_forced_expiry(client):
    before = datetime.now(UTC)
    response = create_url(client, {})
    assert response.status_code == 201
    body = response.json()
    assert len(body["short_code"]) == 6
    assert body["is_custom_alias"] is False
    expires_at = datetime.fromisoformat(body["expires_at"])
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    age = expires_at - before
    assert timedelta(hours=23) < age <= timedelta(hours=24, seconds=60)


def test_guest_short_url_redirects(client):
    short_code = create_url(client, {}).json()["short_code"]

    response = client.get(f"/{short_code}", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "https://example.com/page"


def test_guest_create_caps_requested_expiry(client):
    far_future = (datetime.now(UTC) + timedelta(days=90)).isoformat()
    response = create_url(client, {}, expires_at=far_future)
    assert response.status_code == 201
    expires_at = datetime.fromisoformat(response.json()["expires_at"])
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    assert expires_at <= datetime.now(UTC) + timedelta(hours=24, seconds=60)


def test_guest_create_rejects_custom_alias(client):
    response = create_url(client, {}, custom_alias="promo1")
    assert response.status_code == 403


def test_guest_dedupe_returns_same_code_without_mutating_title(client):
    first = create_url(client, {}, title="First")
    assert first.status_code == 201

    second = create_url(client, {}, title="Second")
    assert second.status_code == 200
    assert second.json()["short_code"] == first.json()["short_code"]
    assert second.json()["title"] == "First"


def test_guest_cannot_list_delete_or_export(client):
    short_code = create_url(client, {}).json()["short_code"]

    assert client.get(f"{BASE}/urls").status_code == 401
    assert client.delete(f"{BASE}/urls/{short_code}").status_code == 401
    assert client.get(f"{BASE}/urls/export-data").status_code == 401
    # Still alive: failed delete must not have removed the guest link.
    assert client.get(f"/{short_code}", follow_redirects=False).status_code == 307


def test_create_with_invalid_token_is_not_a_guest(client):
    headers = {"Authorization": "Bearer not-a-token"}
    assert create_url(client, headers).status_code == 401


def test_guest_create_is_rate_limited(client):
    for index in range(10):
        response = create_url(client, {}, long_url=f"https://example.com/guest-{index}")
        assert response.status_code == 201

    limited = create_url(client, {}, long_url="https://example.com/guest-over")
    assert limited.status_code == 429


def test_signed_in_create_still_never_expires_by_default(client):
    headers = auth_headers(client)
    response = create_url(client, headers)
    assert response.status_code == 201
    assert response.json()["expires_at"] is None


def test_delete_own_url_removes_it(client):
    headers = auth_headers(client)
    short_code = create_url(client, headers).json()["short_code"]

    response = client.delete(f"{BASE}/urls/{short_code}", headers=headers)

    assert response.status_code == 204
    assert client.get(f"/{short_code}", follow_redirects=False).status_code == 404
    assert client.get(f"{BASE}/urls", headers=headers).json()["total"] == 0


def test_delete_other_users_url_returns_404_and_keeps_it(client):
    tony = auth_headers(client, "tony")
    bob = auth_headers(client, "bobby")
    short_code = create_url(client, tony).json()["short_code"]

    response = client.delete(f"{BASE}/urls/{short_code}", headers=bob)

    assert response.status_code == 404
    assert client.get(f"/{short_code}", follow_redirects=False).status_code == 307
    assert client.get(f"{BASE}/urls", headers=tony).json()["total"] == 1


def test_delete_unknown_code_returns_404(client):
    headers = auth_headers(client)

    response = client.delete(f"{BASE}/urls/zzzzzz", headers=headers)

    assert response.status_code == 404


def test_delete_requires_auth(client):
    headers = auth_headers(client)
    short_code = create_url(client, headers).json()["short_code"]

    assert client.delete(f"{BASE}/urls/{short_code}").status_code == 401


def test_delete_evicts_cache_so_same_long_url_can_be_recreated(client, monkeypatch):
    store = fake_cache(monkeypatch)
    headers = auth_headers(client)
    body = create_url(client, headers).json()
    assert len(store) == 1

    response = client.delete(f"{BASE}/urls/{body['short_code']}", headers=headers)

    assert response.status_code == 204
    assert len(store) == 0

    recreated = create_url(client, headers)
    assert recreated.status_code == 201
    assert client.get(f"{BASE}/urls", headers=headers).json()["total"] == 1


def test_search_matches_title_case_insensitively(client):
    headers = auth_headers(client)
    create_url(client, headers, title="Summer Sale", long_url="https://example.com/a")
    create_url(client, headers, title="Winter Party", long_url="https://example.com/b")

    result = client.get(f"{BASE}/urls", params={"q": "summer"}, headers=headers).json()

    assert result["total"] == 1
    assert result["items"][0]["title"] == "Summer Sale"


def test_search_matches_long_url(client):
    headers = auth_headers(client)
    create_url(client, headers, long_url="https://example.com/blue-widget")
    create_url(client, headers, long_url="https://example.com/red-widget")

    result = client.get(f"{BASE}/urls", params={"q": "blue"}, headers=headers).json()

    assert result["total"] == 1
    assert result["items"][0]["long_url"] == "https://example.com/blue-widget"


def test_search_matches_short_code(client):
    headers = auth_headers(client)
    code = create_url(client, headers).json()["short_code"]
    create_url(client, headers, long_url="https://example.com/other")

    result = client.get(f"{BASE}/urls", params={"q": code}, headers=headers).json()

    assert result["total"] == 1
    assert result["items"][0]["short_code"] == code


def test_search_without_matches_returns_zero(client):
    headers = auth_headers(client)
    create_url(client, headers, title="Present")

    result = client.get(f"{BASE}/urls", params={"q": "absent"}, headers=headers).json()

    assert result == {"items": [], "total": 0}


def test_filter_by_kind_custom_and_standard(client):
    headers = auth_headers(client)
    create_url(client, headers, custom_alias="promo1")
    create_url(client, headers, long_url="https://example.com/plain")

    custom = client.get(
        f"{BASE}/urls", params={"kind": "custom"}, headers=headers
    ).json()
    standard = client.get(
        f"{BASE}/urls", params={"kind": "standard"}, headers=headers
    ).json()

    assert custom["total"] == 1
    assert custom["items"][0]["is_custom_alias"] is True
    assert standard["total"] == 1
    assert standard["items"][0]["is_custom_alias"] is False


def test_filter_by_expiry(client):
    headers = auth_headers(client)
    expires_at = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    create_url(client, headers, expires_at=expires_at)
    create_url(client, headers, long_url="https://example.com/forever")

    expiring = client.get(
        f"{BASE}/urls", params={"expiry": "expiring"}, headers=headers
    ).json()
    never = client.get(
        f"{BASE}/urls", params={"expiry": "never"}, headers=headers
    ).json()

    assert expiring["total"] == 1
    assert expiring["items"][0]["expires_at"] is not None
    assert never["total"] == 1
    assert never["items"][0]["expires_at"] is None


def test_search_and_filters_combine_with_pagination(client):
    headers = auth_headers(client)
    for index in range(3):
        create_url(
            client,
            headers,
            title=f"Trip {index}",
            long_url=f"https://example.com/trip-{index}",
        )
    create_url(client, headers, title="Trip alias", custom_alias="trip99")

    result = client.get(
        f"{BASE}/urls",
        params={"q": "trip", "limit": 2, "offset": 2},
        headers=headers,
    ).json()

    assert result["total"] == 4
    assert len(result["items"]) == 2

    custom = client.get(
        f"{BASE}/urls", params={"q": "trip", "kind": "custom"}, headers=headers
    ).json()
    assert custom["total"] == 1
    assert custom["items"][0]["short_code"] == "trip99"


def test_redirect_caches_long_url(client, monkeypatch):
    from sqlmodel import Session

    from database import engine
    from models import Url

    store = fake_cache(monkeypatch)
    headers = auth_headers(client)
    code = create_url(client, headers).json()["short_code"]

    first = client.get(f"/{code}", follow_redirects=False)
    assert first.headers["location"] == "https://example.com/page"
    assert store[f"redirect:{code}"] == "https://example.com/page"

    with Session(engine) as session:
        url = session.get(Url, code)
        url.long_url = "https://example.com/changed"
        session.commit()

    second = client.get(f"/{code}", follow_redirects=False)
    assert second.headers["location"] == "https://example.com/page"


def test_delete_evicts_redirect_cache(client, monkeypatch):
    store = fake_cache(monkeypatch)
    headers = auth_headers(client)
    code = create_url(client, headers).json()["short_code"]
    client.get(f"/{code}", follow_redirects=False)
    assert f"redirect:{code}" in store

    client.delete(f"{BASE}/urls/{code}", headers=headers)

    assert f"redirect:{code}" not in store


def test_root_short_code_redirects(client):
    headers = auth_headers(client)
    code = create_url(client, headers).json()["short_code"]

    response = client.get(f"/{code}", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "https://example.com/page"


def test_root_unknown_short_code_returns_404(client):
    assert client.get("/zzzzzz", follow_redirects=False).status_code == 404


def test_root_expired_short_code_returns_404_and_is_recorded(client):
    from datetime import UTC, datetime, timedelta

    from sqlmodel import Session, select

    from database import engine
    from models import ExpiredUrl, Url

    headers = auth_headers(client)
    expires_at = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    code = create_url(client, headers, expires_at=expires_at).json()["short_code"]
    with Session(engine) as session:
        url = session.get(Url, code)
        url.expires_at = datetime.now(UTC) - timedelta(hours=1)
        session.commit()

    assert client.get(f"/{code}", follow_redirects=False).status_code == 404

    with Session(engine) as session:
        assert session.get(Url, code) is None
        expired = session.scalars(select(ExpiredUrl)).all()
    assert len(expired) == 1
    assert expired[0].short_code == code


def test_health_still_responds(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_root_non_code_path_serves_spa(client):
    from pathlib import Path

    import pytest

    index = Path(__file__).resolve().parent.parent / "dist" / "index.html"
    if not index.exists():
        pytest.skip("frontend build not present")

    response = client.get("/dashboard", headers={"Accept": "text/html"})

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_root_non_code_path_without_html_accept_404s(client):
    assert client.get("/dashboard").status_code == 404


def test_custom_alias_health_is_rejected_as_taken(client):
    headers = auth_headers(client)

    for alias in ["health", "HEALTH", "Health"]:
        response = create_url(client, headers, custom_alias=alias)
        assert response.status_code == 409
        assert response.json()["detail"] == "Short code already exists"


def test_custom_alias_health_rejected_even_for_existing_long_url(client):
    headers = auth_headers(client)
    create_url(client, headers)

    response = create_url(client, headers, custom_alias="health")

    assert response.status_code == 409
    listed = client.get(f"{BASE}/urls", headers=headers)
    assert listed.json()["total"] == 1


def test_custom_alias_assets_and_export_are_rejected_as_taken(client):
    headers = auth_headers(client)

    for alias in ["assets", "ASSETS", "Assets", "export", "EXPORT", "Export"]:
        response = create_url(
            client,
            headers,
            long_url=f"https://example.com/{alias.lower()}",
            custom_alias=alias,
        )
        assert response.status_code == 409, alias
        assert response.json()["detail"] == "Short code already exists"


def test_create_rejects_broken_long_url(client, monkeypatch):
    import routers.urls as urls_module

    def broken(url):
        from fastapi import HTTPException

        raise HTTPException(status_code=422, detail="Long URL is unreachable or broken")

    monkeypatch.setattr(urls_module, "check_url_reachable", broken)
    headers = auth_headers(client)

    response = create_url(client, headers)

    assert response.status_code == 422
    assert "unreachable" in response.json()["detail"]
    listed = client.get(f"{BASE}/urls", headers=headers)
    assert listed.json()["total"] == 0


def test_favicon_is_served(client):
    from pathlib import Path

    import pytest

    favicon = Path(__file__).resolve().parent.parent / "dist" / "favicon.ico"
    if not favicon.exists():
        pytest.skip("frontend build not present")

    response = client.get("/favicon.ico")

    assert response.status_code == 200


def test_legacy_api_redirect_path_is_removed(client):
    headers = auth_headers(client)
    code = create_url(client, headers).json()["short_code"]

    response = client.get(f"{BASE}/urls/{code}", follow_redirects=False)

    # The path remains for DELETE, so GET is not allowed rather than redirecting.
    assert response.status_code == 405
