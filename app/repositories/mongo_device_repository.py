from pymongo import ASCENDING, ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.config import ALERTS_COLLECTION, DEVICES_COLLECTION
from app.models import AlertResponse, DeviceResponse
from app.services.device_service import DeviceAlreadyExistsError


class MongoDeviceRepository:
    def __init__(self, db):
        self.devices = db[DEVICES_COLLECTION]
        self.alerts = db[ALERTS_COLLECTION]

    @staticmethod
    def _device_response(document: dict) -> DeviceResponse:
        data = {key: value for key, value in document.items() if key != "_id"}
        data.setdefault("location", None)
        return DeviceResponse(**data)

    @staticmethod
    def _alert_response(document: dict) -> AlertResponse:
        data = {key: value for key, value in document.items() if key != "_id"}
        return AlertResponse(**data)

    def add_device(self, device: DeviceResponse) -> DeviceResponse:
        document = device.model_dump(mode="json")
        try:
            self.devices.insert_one(document)
        except DuplicateKeyError as error:
            raise DeviceAlreadyExistsError(
                f"Device {device.device_id} already exists"
            ) from error
        return self._device_response(document)

    def list_devices(self) -> list[DeviceResponse]:
        documents = self.devices.find({}, {"_id": False}).sort("device_id", ASCENDING)
        return [self._device_response(document) for document in documents]

    def get_device(self, device_id: str) -> DeviceResponse | None:
        document = self.devices.find_one({"device_id": device_id}, {"_id": False})
        return self._device_response(document) if document else None

    def update_status(self, device_id: str, status: str) -> DeviceResponse:
        document = self.devices.find_one_and_update(
            {"device_id": device_id},
            {"$set": {"status": status}},
            return_document=ReturnDocument.AFTER,
            projection={"_id": False},
        )
        if document is None:
            raise LookupError(device_id)
        return self._device_response(document)

    def save_alert(self, alert: AlertResponse) -> None:
        self.alerts.insert_one(alert.model_dump())

    def list_alerts(self) -> list[AlertResponse]:
        documents = self.alerts.find({}, {"_id": False}).sort("timestamp", ASCENDING)
        return [self._alert_response(document) for document in documents]