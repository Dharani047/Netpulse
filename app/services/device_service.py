from __future__ import annotations

import structlog

from app.events import create_offline_alert
from app.models import AlertResponse, DeviceCreate, DeviceResponse, DeviceSummary
from app.repositories.contracts import DeviceRepository


class DeviceAlreadyExistsError(Exception):
    pass


class DeviceNotFoundError(Exception):
    pass


class DeviceService:
    logger = structlog.get_logger("netpulse.service")

    def __init__(self, repository: DeviceRepository):
        self.repository = repository

    def register(self, device: DeviceCreate) -> DeviceResponse:
        if self.repository.get_device(device.device_id) is not None:
            raise DeviceAlreadyExistsError(f"Device {device.device_id} already exists")
        registered = self.repository.add_device(DeviceResponse(**device.model_dump()))
        self.logger.info("device_registered", device_id=registered.device_id)
        return registered

    def list(self) -> list[DeviceResponse]:
        return self.repository.list_devices()

    def get_device_summary(self) -> DeviceSummary:
        devices = self.repository.list_devices()
        return DeviceSummary(
            total_devices=len(devices),
            online_count=sum(device.status == "online" for device in devices),
            offline_count=sum(device.status == "offline" for device in devices),
            device_types=sorted({device.device_type for device in devices}),
        )

    def get(self, device_id: str) -> DeviceResponse:
        device = self.repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(f"Device {device_id} not found")
        return device

    def update_status(self, device_id: str, status: str) -> DeviceResponse:
        previous = self.get(device_id)
        device = self.repository.update_status(device_id, status)
        if previous.status != device.status:
            self.logger.info("device_status_changed", device_id=device_id, status=device.status)
        if previous.status == "online" and device.status == "offline":
            create_offline_alert(self.repository, device_id)
        return device

    def list_alerts(self) -> list[AlertResponse]:
        return self.repository.list_alerts()