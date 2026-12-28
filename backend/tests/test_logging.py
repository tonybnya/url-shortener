"""
Script Name : test_logging.py
Description : Tests for stdout application logging
Author      : @tonybnya
"""

import asyncio
import logging

import pytest


@pytest.fixture(autouse=True)
def restore_root_logging():
    root = logging.getLogger()
    saved_handlers = list(root.handlers)
    saved_level = root.level
    yield
    root.handlers[:] = saved_handlers
    root.setLevel(saved_level)


def test_setup_logging_uses_log_level_env(monkeypatch):
    from app_logging import setup_logging

    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    setup_logging()
    assert logging.getLogger().level == logging.DEBUG


def test_setup_logging_invalid_level_falls_back_to_info(monkeypatch, caplog):
    from app_logging import setup_logging

    monkeypatch.setenv("LOG_LEVEL", "LOUD")
    with caplog.at_level(logging.WARNING):
        setup_logging()
        assert logging.getLogger().level == logging.INFO
        assert "LOUD" in caplog.text


def test_setup_logging_is_idempotent():
    from app_logging import setup_logging

    setup_logging()
    setup_logging()
    owned = [
        handler
        for handler in logging.getLogger().handlers
        if getattr(handler, "_shortli", False)
    ]
    assert len(owned) == 1


def test_setup_logging_suppresses_uvicorn_access_log():
    from app_logging import setup_logging

    uvicorn_access = logging.getLogger("uvicorn.access")
    saved = uvicorn_access.level
    try:
        setup_logging()
        assert uvicorn_access.level >= logging.WARNING
        assert uvicorn_access.getEffectiveLevel() >= logging.WARNING
    finally:
        uvicorn_access.setLevel(saved)


def test_request_middleware_logs_method_path_and_status(client, caplog):
    with caplog.at_level(logging.INFO, logger="main"):
        response = client.get("/missing?token=TOPSECRET")
    assert response.status_code == 404
    main_text = "\n".join(
        record.getMessage() for record in caplog.records if record.name == "main"
    )
    assert "GET /missing 404" in main_text
    assert "TOPSECRET" not in main_text
    assert "token=" not in main_text


def test_request_middleware_logs_health_at_debug(client, caplog):
    with caplog.at_level(logging.DEBUG, logger="main"):
        response = client.get("/health")
    assert response.status_code == 200
    records = [r for r in caplog.records if r.name == "main"]
    assert records
    assert all(r.levelno == logging.DEBUG for r in records)


def test_cache_redis_error_is_logged_at_debug(caplog):
    import cache
    import redis

    class BrokenClient:
        def get(self, key):
            raise redis.RedisError("boom")

        def set(self, key, value, ex=None):
            raise redis.RedisError("boom")

        def delete(self, key):
            raise redis.RedisError("boom")

    original = cache.get_redis_client
    cache.get_redis_client = lambda: BrokenClient()
    try:
        with caplog.at_level(logging.DEBUG, logger="cache"):
            assert cache.get_cached("some-key") is None
            cache.set_cached("some-key", "value", 60)
            cache.delete_cached("some-key")
    finally:
        cache.get_redis_client = original
    assert "RedisError" in caplog.text


def test_build_limiter_logs_warning_without_url_secret(caplog):
    from routers.auth import build_limiter

    url = "redis://user:SUPERSECRET@127.0.0.1:1/0"
    with caplog.at_level(logging.WARNING, logger="routers.auth"):
        build_limiter(url)
    assert "Redis unreachable" in caplog.text
    assert "SUPERSECRET" not in caplog.text


def test_purge_loop_logs_exception(caplog, monkeypatch):
    import main
    import routers.urls as urls_module

    def boom(session):
        raise RuntimeError("purge boom")

    monkeypatch.setattr(urls_module, "purge_expired_urls", boom)

    async def stop():
        raise asyncio.CancelledError

    monkeypatch.setattr(main.asyncio, "sleep", lambda seconds: stop())

    with caplog.at_level(logging.ERROR, logger="main"):
        with pytest.raises(asyncio.CancelledError):
            asyncio.run(main.purge_expired_loop())
    assert "purge_expired_urls failed" in caplog.text
    assert "purge boom" in caplog.text
