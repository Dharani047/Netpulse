from pymongo import ASCENDING

from app.config import ALERTS_COLLECTION, DEVICES_COLLECTION


def ensure_indexes(db) -> None:
    db[DEVICES_COLLECTION].create_index("device_id", unique=True)
    db[ALERTS_COLLECTION].create_index(
        [("device_id", ASCENDING), ("timestamp", ASCENDING)]
    )