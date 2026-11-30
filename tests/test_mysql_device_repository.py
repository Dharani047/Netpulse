import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.models import Alert, Device
from app.db import session as database_session
from app.db.session import Base
from app.main import app
from app.models import DeviceCreate
from app.repositories.mysql_device_repository import MySqlDeviceRepository
from app.routes import devices
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceService,
)


@pytest.fixture
def repository():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = SessionLocal()
    try:
        yield MySqlDeviceRepository(session)
    finally:
        session.close()
        engine.dispose()


@pytest.fixture
def service(repository):
    return DeviceService(repository)


@pytest.fixture
def device():
    return DeviceCreate(
        device_id="RTR-101",
        name="Branch Router",
        device_type="router",
        ip_address="192.168.10.1",
    )


def test_repository_duplicate_and_offline_transition(service, device):
    service.register(device)

    with pytest.raises(DeviceAlreadyExistsError):
        service.register(device)

    service.update_status("RTR-101", "offline")
    service.update_status("RTR-101", "offline")

    assert len(service.list_alerts()) == 1
    assert service.list_alerts()[0].device_id == "RTR-101"


def test_optional_location_round_trips(service, device):
    service.register(device.model_copy(update={"location": "North wing"}))

    assert service.get("RTR-101").location == "North wing"


def test_request_rolls_back_status_when_alert_fails(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    monkeypatch.setattr(database_session, "SessionLocal", sessionmaker(bind=engine, autoflush=False))
    monkeypatch.setattr(devices, "REPOSITORY_BACKEND", "sqlite")
    payload = {
        "device_id": "RTR-101", "name": "Branch Router", "device_type": "router",
        "ip_address": "192.168.10.1", "status": "online",
    }
    with TestClient(app, raise_server_exceptions=False) as client:
        assert client.post("/devices", json=payload).status_code == 201

        def fail_alert(repository, alert):
            raise RuntimeError("alert persistence failed")

        monkeypatch.setattr(MySqlDeviceRepository, "save_alert", fail_alert)
        assert client.patch("/devices/RTR-101/status", json={"status": "offline"}).status_code == 500
        assert client.get("/devices/RTR-101").json()["status"] == "online"
        assert client.get("/alerts").json() == []
    engine.dispose()
