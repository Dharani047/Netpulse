from datetime import datetime, timezone

from typing import Protocol

import structlog

from app.models import AlertResponse


class AlertRepository(Protocol):
    def save_alert(self, alert: AlertResponse) -> None:
        ...


def create_offline_alert(repository: AlertRepository, device_id: str) -> None:
    repository.save_alert(
        AlertResponse(
            device_id=device_id,
            message=f"Device {device_id} went offline.",
            timestamp=datetime.now(timezone.utc),
        )
    )
    structlog.get_logger("netpulse.events").info("offline_alert_created", device_id=device_id)