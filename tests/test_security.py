import pytest
from datetime import timedelta
from jose import JWTError
from backend.security import hash_password, verify_password, create_access_token, decode_token
from backend.deps import require_role
from backend.schemas import UserResponse
from unittest.mock import MagicMock

def test_hash_verify_password():
    pw = "securepassword"
    hashed = hash_password(pw)
    assert hashed != pw
    assert verify_password(pw, hashed)
    assert not verify_password("wrongpassword", hashed)

def test_create_and_decode_access_token():
    data = {"sub": "alice", "role": "admin"}
    token = create_access_token(data, expires_delta=timedelta(minutes=5))
    assert isinstance(token, str)
    token_data = decode_token(token)
    assert token_data.username == "alice"
    assert token_data.role == "admin"

def test_invalid_token_raises():
    with pytest.raises(Exception):
        decode_token("invalid.token.here")

def test_expired_token_raises():
    data = {"sub": "bob", "role": "viewer"}
    token = create_access_token(data, expires_delta=timedelta(seconds=-1))
    with pytest.raises(Exception):
        decode_token(token)

def test_require_role_allows():
    mock_user = MagicMock()
    mock_user.role = "admin"
    checker = require_role("admin", "manager")
    result = checker(mock_user)
    assert result == mock_user

def test_require_role_denies():
    from fastapi import HTTPException
    mock_user = MagicMock()
    mock_user.role = "viewer"
    checker = require_role("admin")
    with pytest.raises(HTTPException) as exc:
        checker(mock_user)
    assert exc.value.status_code == 403
