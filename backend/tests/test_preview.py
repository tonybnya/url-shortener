"""
Script Name : test_preview.py
Description : URL preview endpoint and extraction tests
Author      : @tonybnya
"""

BASE = "/api/v1"

OG_HTML = """
<html><head>
<title>Plain Title</title>
<meta property="og:title" content="OG Title">
<meta property="og:description" content="A great product for summer trips">
</head><body>hi</body></html>
"""


def auth_headers(client, username: str = "tony") -> dict[str, str]:
    credentials = {"username": username, "password": "secret123"}
    client.post(f"{BASE}/auth/register", json=credentials)
    response = client.post(f"{BASE}/auth/login", json=credentials)
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_extract_prefers_og_title_and_description():
    from routers.urls import extract_preview

    preview = extract_preview(OG_HTML)

    assert preview["title"] == "OG Title"
    assert preview["description"] == "A great product for summer trips"


def test_extract_falls_back_to_title_tag_and_meta_description():
    from routers.urls import extract_preview

    html = (
        "<html><head><title>  Fallback Title  </title>"
        '<meta name="description" content="Fallback description"></head></html>'
    )
    preview = extract_preview(html)

    assert preview["title"] == "Fallback Title"
    assert preview["description"] == "Fallback description"


def test_extract_empty_html_returns_nothing():
    from routers.urls import extract_preview

    preview = extract_preview("<html><head></head><body></body></html>")

    assert preview == {"title": None, "description": None, "tags": []}


def test_extract_title_capped_at_100_chars():
    from routers.urls import extract_preview

    html = f"<html><head><title>{'x' * 150}</title></head></html>"
    preview = extract_preview(html)

    assert len(preview["title"]) == 100


def test_tags_classify_shopping_and_travel():
    from routers.urls import extract_preview

    shopping = extract_preview(OG_HTML, url="https://shop.example.com/summer-sale")
    assert "shopping" in shopping["tags"]

    travel = extract_preview(
        "<html><head><title>Book your flight</title></head></html>",
        url="https://example.com/flights/hotels",
    )
    assert "travel" in travel["tags"]


def test_preview_works_without_auth(client, monkeypatch):
    import routers.urls as urls_module

    monkeypatch.setattr(urls_module, "fetch_url_text", lambda url: (OG_HTML, 200))

    response = client.post(f"{BASE}/urls/preview", json={"url": "https://example.com"})

    assert response.status_code == 200
    assert response.json()["title"] == "OG Title"


def test_preview_with_invalid_token_is_rejected(client):
    response = client.post(
        f"{BASE}/urls/preview",
        json={"url": "https://example.com"},
        headers={"Authorization": "Bearer not-a-token"},
    )
    assert response.status_code == 401


def test_preview_endpoint_returns_fetched_preview(client, monkeypatch):
    import routers.urls as urls_module

    monkeypatch.setattr(urls_module, "fetch_url_text", lambda url: (OG_HTML, 200))
    headers = auth_headers(client)

    response = client.post(
        f"{BASE}/urls/preview",
        json={"url": "https://shop.example.com/summer-sale"},
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()
    assert data["reachable"] is True
    assert data["http_status"] == 200
    assert data["title"] == "OG Title"
    assert data["description"] == "A great product for summer trips"
    assert "shopping" in data["tags"]


def test_preview_endpoint_fetch_failure_returns_empty_preview(client, monkeypatch):
    import routers.urls as urls_module

    def boom(url):
        raise OSError("network down")

    monkeypatch.setattr(urls_module, "fetch_url_text", boom)
    headers = auth_headers(client)

    response = client.post(
        f"{BASE}/urls/preview",
        json={"url": "https://example.com/unreachable"},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json() == {
        "title": None,
        "description": None,
        "tags": [],
        "alias_suggestions": [],
        "reachable": False,
        "http_status": None,
    }


def test_preview_rejects_private_ip_url(client):
    headers = auth_headers(client)

    response = client.post(
        f"{BASE}/urls/preview",
        json={"url": "http://127.0.0.1/admin"},
        headers=headers,
    )

    assert response.status_code == 422


def test_alias_suggestions_are_valid_codes():
    import re

    from routers.urls import generate_alias_suggestions

    suggestions = generate_alias_suggestions(
        "https://shop.example.com/summer-sale", "Summer Sale"
    )

    assert 1 <= len(suggestions) <= 3
    assert all(re.fullmatch(r"[a-z0-9_-]{6}", code) for code in suggestions)


def test_alias_suggestions_skip_reserved_and_taken():
    from routers.urls import generate_alias_suggestions

    suggestions = generate_alias_suggestions(
        "https://example.com/health", "Health", taken_lower={"summer"}
    )

    assert "health" not in suggestions
    assert "summer" not in suggestions


def test_preview_endpoint_includes_alias_suggestions(client, monkeypatch):
    import routers.urls as urls_module

    monkeypatch.setattr(urls_module, "fetch_url_text", lambda url: (OG_HTML, 200))
    headers = auth_headers(client)
    create_url = client.post(
        f"{BASE}/urls",
        json={"long_url": "https://example.com/taken", "custom_alias": "ogtitl"},
        headers=headers,
    )
    assert create_url.status_code == 201

    response = client.post(
        f"{BASE}/urls/preview",
        json={"url": "https://shop.example.com/summer-sale"},
        headers=headers,
    )

    assert response.status_code == 200
    suggestions = response.json()["alias_suggestions"]
    assert suggestions
    assert "ogtitl" not in suggestions


def test_preview_reports_http_error_status(client, monkeypatch):
    import urllib.error

    import routers.urls as urls_module

    def gone(url):
        raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

    monkeypatch.setattr(urls_module, "fetch_url_text", gone)
    headers = auth_headers(client)

    response = client.post(
        f"{BASE}/urls/preview",
        json={"url": "https://example.com/gone"},
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()
    assert data["reachable"] is False
    assert data["http_status"] == 404


def test_check_reachable_treats_bot_block_as_reachable(monkeypatch):
    import urllib.error

    import routers.urls as urls_module

    def blocked(url):
        raise urllib.error.HTTPError(url, 403, "Forbidden", {}, None)

    monkeypatch.setattr(urls_module, "_open_url", blocked)
    urls_module.check_url_reachable("https://example.com/protected")


def test_check_reachable_rejects_404(monkeypatch):
    import urllib.error

    import pytest
    from fastapi import HTTPException

    import routers.urls as urls_module

    def gone(url):
        raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

    monkeypatch.setattr(urls_module, "_open_url", gone)
    with pytest.raises(HTTPException) as excinfo:
        urls_module.check_url_reachable("https://example.com/gone")
    assert excinfo.value.status_code == 422
