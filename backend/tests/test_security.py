"""
Script Name : test_urls.py
Description : URL endpoint tests
Author      : @tonybnya
"""

from uuid import uuid4

from security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_hash_is_not_plaintext():
    assert hash_password("secret123") != "secret123"


def test_verify_password():
    hashed = hash_password("secret123")
    assert verify_password("secret123", hashed)
    assert not verify_password("wrongpass", hashed)


def test_token_roundtrip():
    user_id = uuid4()
    assert decode_access_token(create_access_token(user_id)) == user_id
