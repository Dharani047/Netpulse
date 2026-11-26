from datetime import timezone

import pytest

from app.models import DeviceCreate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def service():
    return DeviceService(InMemoryDeviceRepository())


@pytest.fixture
def device():
    return DeviceCreate(
        device_id="RTR-101",
        name="Branch Router",
        device_type="router",
        ip_address="192.168.10.1",
    )


def test_registration(service, device):
    registered = service.register(device)
    assert registered.device_id == "RTR-101"
    assert registered.status == "online"
    assert service.get("RTR-101") == registered
    assert service.list() == [registered]


def test_duplicate_device(service, device):
    service.register(device)
    with pytest.raises(DeviceAlreadyExistsError):
        service.register(device)


@pytest.mark.parametrize("operation", ["get", "update_status"])
def test_missing_device(service, operation):
    with pytest.raises(DeviceNotFoundError):
        if operation == "get":
            service.get("missing")
        else:
            service.update_status("missing", "offline")


def test_initial_offline_registration_has_no_alert(service, device):
    service.register(device.model_copy(update={"status": "offline"}))
    assert service.list_alerts() == []


def test_offline_transition_and_repeated_update(service, device):
    service.register(device)
    assert service.update_status("RTR-101", "offline").status == "offline"
    service.update_status("RTR-101", "offline")
    alerts = service.list_alerts()
    assert len(alerts) == 1
    assert alerts[0].device_id == "RTR-101"
    assert "offline" in alerts[0].message
    assert alerts[0].timestamp.utcoffset() == timezone.utc.utcoffset(None)


def test_new_transition_creates_another_alert(service, device):
    service.register(device)
    service.update_status("RTR-101", "offline")
    service.update_status("RTR-101", "online")
    service.update_status("RTR-101", "offline")
    assert len(service.list_alerts()) == 2


def test_returned_objects_cannot_mutate_storage(service, device):
    registered = service.register(device)
    registered.name = "Changed"
    service.list()[0].name = "Changed again"
    assert service.get("RTR-101").name == "Branch Router"
    service.update_status("RTR-101", "offline")
    service.list_alerts()[0].message = "Changed"
    assert "offline" in service.list_alerts()[0].message