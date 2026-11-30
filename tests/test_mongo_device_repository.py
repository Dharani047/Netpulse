from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest
from pymongo.errors import DuplicateKeyError
from fastapi.testclient import TestClient

from app.db.collections import ensure_indexes
from app.models import AlertResponse, DeviceResponse
from app.repositories.mongo_device_repository import MongoDeviceRepository
from app.routes import devices as device_routes
from app.services.device_service import DeviceAlreadyExistsError


@pytest.fixture
def repository():
    devices = MagicMock()
    alerts = MagicMock()
    db = MagicMock()
    db.__getitem__.side_effect = {"devices": devices, "alerts": alerts}.__getitem__
    return MongoDeviceRepository(db), devices, alerts


def make_device(**overrides):
    values = {
        "device_id": "RTR-101",
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.1",
        "status": "online",
    }
    return DeviceResponse(**(values | overrides))


def test_add_device_serializes_location_and_hides_mongo_id(repository):
    repo, devices, _ = repository

    def insert(document):
        document["_id"] = "mongo-id"

    devices.insert_one.side_effect = insert
    result = repo.add_device(make_device(location="North wing"))

    assert result.location == "North wing"
    assert "_id" not in result.model_dump()
    assert devices.insert_one.call_args.args[0]["ip_address"] == "192.168.10.1"


def test_duplicate_device_id_is_translated(repository):
    repo, devices, _ = repository
    devices.insert_one.side_effect = DuplicateKeyError("duplicate key")

    with pytest.raises(DeviceAlreadyExistsError):
        repo.add_device(make_device())


def test_old_documents_without_location_remain_readable(repository):
    repo, devices, _ = repository
    devices.find_one.return_value = {
        "_id": "mongo-id",
        "device_id": "RTR-101",
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.1",
        "status": "online",
    }

    result = repo.get_device("RTR-101")

    assert result.location is None
    assert "_id" not in result.model_dump()


def test_update_status_returns_updated_device(repository):
    repo, devices, _ = repository
    devices.find_one_and_update.return_value = {
        "device_id": "RTR-101",
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.1",
        "status": "offline",
    }

    result = repo.update_status("RTR-101", "offline")

    assert result.status == "offline"
    assert devices.find_one_and_update.call_args.args[1] == {
        "$set": {"status": "offline"}
    }


def test_alert_timestamps_round_trip(repository):
    repo, _, alerts = repository
    timestamp = datetime.now(timezone.utc)
    alert = AlertResponse(
        device_id="RTR-101", message="Device went offline", timestamp=timestamp
    )
    repo.save_alert(alert)
    alerts.find.return_value.sort.return_value = [
        {"_id": "mongo-id", **alert.model_dump()}
    ]

    result = repo.list_alerts()

    assert result == [alert]


def test_indexes_are_created_idempotently():
    devices = MagicMock()
    alerts = MagicMock()
    db = MagicMock()
    db.__getitem__.side_effect = {"devices": devices, "alerts": alerts}.__getitem__
    ensure_indexes(db)
    ensure_indexes(db)

    devices.create_index.assert_called_with("device_id", unique=True)
    alerts.create_index.assert_called_with([("device_id", 1), ("timestamp", 1)])
    assert devices.create_index.call_count == 2
    assert alerts.create_index.call_count == 2


def test_mongo_lifespan_initializes_indexes_and_closes_client(monkeypatch):
    from app import main

    db = object()
    initialize = MagicMock()
    close = MagicMock()
    monkeypatch.setattr(main, "REPOSITORY_BACKEND", "mongo")
    monkeypatch.setattr(main, "get_mongo_db", lambda: db)
    monkeypatch.setattr(main, "ensure_indexes", initialize)
    monkeypatch.setattr(main, "close_mongo_client", close)

    with TestClient(main.app):
        initialize.assert_called_once_with(db)

    close.assert_called_once_with()


def test_mongo_backend_selects_mongo_repository(monkeypatch):
    db = MagicMock()
    monkeypatch.setattr(device_routes, "REPOSITORY_BACKEND", "mongo")
    monkeypatch.setattr(device_routes, "get_mongo_db", lambda: db)
    monkeypatch.setattr(
        device_routes,
        "get_db",
        lambda: pytest.fail("Mongo backend should not open a SQL session"),
    )

    dependency = device_routes.get_request_db()
    assert next(dependency) is None
    dependency.close()
    service = device_routes.get_service(MagicMock())

    assert isinstance(service.repository, MongoDeviceRepository)
    assert service.repository.devices is db["devices"]