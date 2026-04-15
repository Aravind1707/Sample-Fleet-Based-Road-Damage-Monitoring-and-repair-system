import pytest
from backend.utils.security import hash_password, verify_password, create_access_token, decode_token


def test_password_hash():
    hashed = hash_password("secret123")
    assert verify_password("secret123", hashed)
    assert not verify_password("wrong", hashed)


def test_jwt_token():
    token = create_access_token({"sub": "testuser", "role": "admin"})
    payload = decode_token(token)
    assert payload["sub"] == "testuser"
    assert payload["role"] == "admin"
