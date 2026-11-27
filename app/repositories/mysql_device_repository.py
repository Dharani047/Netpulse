from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import Alert, Device
from app.models import AlertResponse, DeviceResponse
from app.services.device_service import DeviceAlreadyExistsError


class MySqlDeviceRepository:
    def __init__(self, session: Session):
        self.session = session

    @staticmethod
    def _device_response(device: Device) -> DeviceResponse:
        return DeviceResponse(
            device_id=device.device_id,
            name=device.name,
            device_type=device.device_type,
            ip_address=device.ip_address,
            status=device.status,
        )

    def add_device(self, device: DeviceResponse) -> DeviceResponse:
        row = Device(
            device_id=device.device_id,
            name=device.name,
            device_type=device.device_type,
            ip_address=str(device.ip_address),
            status=device.status,
        )
        self.session.add(row)
        try:
            self.session.commit()
            self.session.refresh(row)
        except IntegrityError as error:
            self.session.rollback()
            raise DeviceAlreadyExistsError(f"Device {device.device_id} already exists") from error
        return self._device_response(row)

    def list_devices(self) -> list[DeviceResponse]:
        rows = self.session.scalars(select(Device).order_by(Device.id)).all()
        return [self._device_response(row) for row in rows]

    def get_device(self, device_id: str) -> DeviceResponse | None:
        row = self.session.scalar(select(Device).where(Device.device_id == device_id))
        return self._device_response(row) if row else None

    def update_status(self, device_id: str, status: str) -> DeviceResponse:
        row = self.session.scalar(select(Device).where(Device.device_id == device_id))
        if row is None:
            raise LookupError(device_id)
        row.status = status
        try:
            self.session.commit()
            self.session.refresh(row)
        except IntegrityError:
            self.session.rollback()
            raise
        return self._device_response(row)

    def save_alert(self, alert: AlertResponse) -> None:
        row = Alert(
            device_id=alert.device_id,
            message=alert.message,
            timestamp=alert.timestamp,
        )
        self.session.add(row)
        try:
            self.session.commit()
        except IntegrityError:
            self.session.rollback()
            raise

    def list_alerts(self) -> list[AlertResponse]:
        rows = self.session.scalars(select(Alert).order_by(Alert.id)).all()
        return [
            AlertResponse(
                device_id=row.device_id,
                message=row.message,
                timestamp=row.timestamp,
            )
            for row in rows
        ]
