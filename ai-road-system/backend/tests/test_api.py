import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_register_and_login():
    # Register (may return 400 if user already exists from a prior test run)
    resp = client.post(
        "/auth/register",
        json={"username": "testuser", "password": "test1234", "role": "admin"},
    )
    assert resp.status_code in (200, 400)

    # Login
    resp = client.post(
        "/auth/login",
        data={"username": "testuser", "password": "test1234"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert "refresh_token" in data
