import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.logging_config import redact_sensitive_fields
from app.repositories.device_repository import InMemoryDeviceRepository
from app.routes import devices
from app.services.device_service import DeviceService


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(devices, "service", DeviceService(InMemoryDeviceRepository()))
    with TestClient(app) as test_client:
        yield test_client


def test_endpoints_and_transition(client):
    payload = {
        "device_id": "RTR-101",
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.1",
        "status": "online",
    }
    assert client.get("/health").json() == {"status": "ok"}
    assert client.post("/devices", json=payload).status_code == 201
    assert client.post("/devices", json=payload).status_code == 409
    assert len(client.get("/devices").json()) == 1
    assert client.get("/devices/RTR-101").json()["status"] == "online"
    for _ in range(2):
        response = client.patch("/devices/RTR-101/status", json={"status": "offline"})
        assert response.status_code == 200
        assert response.json()["status"] == "offline"
    alerts = client.get("/alerts").json()
    assert len(alerts) == 1
    assert alerts[0]["device_id"] == "RTR-101"
    assert client.get("/devices/missing").status_code == 404
    assert client.patch("/devices/missing/status", json={"status": "offline"}).status_code == 404


@pytest.mark.parametrize(
    ("field", "value"),
    [("ip_address", "::1"), ("device_type", "desktop"), ("status", "unknown")],
)
def test_invalid_device_returns_422(client, field, value):
    payload = {
        "device_id": "RTR-101",
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.1",
    }
    payload[field] = value
    assert client.post("/devices", json=payload).status_code == 422


def test_summary_and_simulated_probe(client):
    payload = {
        "device_id": "RTR-101",
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.1",
    }
    assert client.get("/devices/summary").json() == {
        "total_devices": 0,
        "online_count": 0,
        "offline_count": 0,
        "device_types": [],
    }
    assert client.post("/devices", json=payload).status_code == 201
    assert client.post("/devices", json={**payload, "device_id": "SW-102", "device_type": "switch", "status": "offline"}).status_code == 201
    assert client.get("/devices/summary").json() == {
        "total_devices": 2,
        "online_count": 1,
        "offline_count": 1,
        "device_types": ["router", "switch"],
    }
    assert client.get("/devices/RTR-101/probe").json() == {
        "device_id": "RTR-101", "reachable": True, "simulated": True,
    }
    assert client.get("/devices/missing/probe").status_code == 404
    assert client.get("/alerts").json() == []


def test_openapi_documents_eight_endpoints(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert sum(len(methods) for methods in paths.values()) == 8
    assert "409" in paths["/devices"]["post"]["responses"]
    assert "404" in paths["/devices/{device_id}"]["get"]["responses"]
    assert "404" in paths["/devices/{device_id}/status"]["patch"]["responses"]
    assert client.get("/docs").status_code == 200


def test_request_ids_and_sensitive_field_redaction(client):
    response = client.get("/health", headers={"X-Request-ID": "lab-trace-401"})
    assert response.headers["X-Request-ID"] == "lab-trace-401"
    response = client.get("/health", headers={"X-Request-ID": "invalid id!"})
    assert len(response.headers["X-Request-ID"]) == 32
    assert response.headers["X-Request-ID"].isalnum()
    assert redact_sensitive_fields(None, "info", {"nested": [{"token": "example"}]}) == {
        "nested": [{"token": "***"}]
    }