import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"

def test_register_and_login():
    reg = client.post("/auth/register", json={
        "username": "testuser",
        "email": "testuser@example.com",
        "password": "testpass123",
        "role": "admin",
    })
    assert reg.status_code in (200, 400)

    login = client.post("/auth/login", data={"username": "testuser", "password": "testpass123"})
    assert login.status_code == 200
    data = login.json()
    assert "access_token" in data
    assert "refresh_token" in data
    return data["access_token"]

def test_vehicle_upload():
    token_resp = client.post("/auth/login", data={"username": "testuser", "password": "testpass123"})
    if token_resp.status_code != 200:
        client.post("/auth/register", json={
            "username": "testuser2",
            "email": "testuser2@example.com",
            "password": "testpass123",
            "role": "admin",
        })
        token_resp = client.post("/auth/login", data={"username": "testuser2", "password": "testpass123"})

    payload = {
        "vehicle_id": "test-vehicle-001",
        "lat": 12.9716,
        "lon": 77.5946,
        "timestamp": "2024-01-01T12:00:00",
        "damage_score": 0.3,
        "severity": "Low",
        "damage_type": "crack",
        "confidence": 0.9,
    }
    resp = client.post("/vehicle/upload", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "segment_id" in data
    assert "route_id" in data

def test_offline_sync():
    payload = [
        {
            "vehicle_id": "offline-test-001",
            "lat": 12.9700,
            "lon": 77.5900,
            "timestamp": "2024-01-01T10:00:00",
            "damage_score": 0.5,
            "severity": "Medium",
            "damage_type": "pothole",
            "confidence": 0.85,
        },
        {
            "vehicle_id": "offline-test-001",
            "lat": 12.9705,
            "lon": 77.5905,
            "timestamp": "2024-01-01T10:01:00",
            "damage_score": 0.6,
            "severity": "High",
            "damage_type": "rutting",
            "confidence": 0.9,
        },
    ]
    resp = client.post("/vehicle/offline/sync", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "synced" in data
    assert data["synced"] == 2

def test_get_complaints():
    token_resp = client.post("/auth/login", data={"username": "testuser", "password": "testpass123"})
    if token_resp.status_code != 200:
        return
    token = token_resp.json().get("access_token")
    resp = client.get("/vehicle/complaints", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
