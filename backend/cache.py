"""
Script Name : cache.py
Description : Optional Redis cache, fail-open when REDIS_URL is unset or Redis is down
Author      : @tonybnya
"""

import logging
import os

import redis

logger = logging.getLogger(__name__)

_client: redis.Redis | None = None
_client_url: str | None = None


def get_redis_client() -> redis.Redis | None:
    global _client, _client_url

    url = os.getenv("REDIS_URL", "").strip()
    if not url:
        return None
    if _client is None or _client_url != url:
        _client = redis.Redis.from_url(
            url, socket_connect_timeout=0.5, socket_timeout=0.5
        )
        _client_url = url
    return _client


def get_cached(key: str) -> str | None:
    client = get_redis_client()
    if client is None:
        return None
    try:
        value = client.get(key)
    except redis.RedisError as exc:
        logger.debug("Redis get failed (%s)", exc.__class__.__name__)
        return None
    if value is None:
        return None
    return value.decode("utf-8") if isinstance(value, bytes) else str(value)


def set_cached(key: str, value: str, ttl_seconds: int | None = None) -> None:
    client = get_redis_client()
    if client is None:
        return
    try:
        client.set(key, value, ex=ttl_seconds)
    except redis.RedisError as exc:
        logger.debug("Redis set failed (%s)", exc.__class__.__name__)


def delete_cached(key: str) -> None:
    client = get_redis_client()
    if client is None:
        return
    try:
        client.delete(key)
    except redis.RedisError as exc:
        logger.debug("Redis delete failed (%s)", exc.__class__.__name__)
