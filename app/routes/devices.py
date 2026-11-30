from collections.abc import Generator

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from starlette.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.config import REPOSITORY_BACKEND
from app.db.session import get_db
from app.db.mongo import get_db as get_mongo_db
from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceProbeResponse,
    DeviceResponse,
    DeviceSummary,
    StatusUpdate,
)
from app.repositories.device_repository import InMemoryDeviceRepository
from app.repositories.mysql_device_repository import MySqlDeviceRepository
from app.repositories.mongo_device_repository import MongoDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)
from app.services.probe import simulate_device_probe

router = APIRouter()
route_logger = structlog.get_logger("netpulse.routes")
repository = InMemoryDeviceRepository()
service = DeviceService(repository)


def get_request_db() -> Generator[Session | None, None, None]:
    if REPOSITORY_BACKEND in {"mysql", "sqlite"}:
        yield from get_db()
    else:
        yield None


def get_service(db: Session | None = None) -> DeviceService:
    if REPOSITORY_BACKEND == "mongo":
        return DeviceService(MongoDeviceRepository(get_mongo_db()))
    if REPOSITORY_BACKEND in {"mysql", "sqlite"}:
        if db is None:
            raise RuntimeError("SQL backends require a database session")
        return DeviceService(MySqlDeviceRepository(db))
    return service


@router.post(
    "/devices",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "Device ID already exists"}},
)
def register_device(device: DeviceCreate, db: Session | None = Depends(get_request_db, scope="function")):
    route_logger.info("device_registration_requested", device_id=device.device_id)
    try:
        return get_service(db).register(device)
    except DeviceAlreadyExistsError as error:
        route_logger.warning("domain_error", error_type="DeviceAlreadyExistsError", status_code=409, device_id=device.device_id)
        raise HTTPException(status_code=409, detail=str(error)) from error


@router.get("/devices", response_model=list[DeviceResponse])
def list_devices(db: Session | None = Depends(get_request_db, scope="function")):
    return get_service(db).list()


@router.get("/devices/summary", response_model=DeviceSummary)
def get_device_summary(db: Session | None = Depends(get_request_db, scope="function")):
    return get_service(db).get_device_summary()


@router.get(
    "/devices/{device_id}",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found"}},
)
def get_device(device_id: str, db: Session | None = Depends(get_request_db, scope="function")):
    try:
        return get_service(db).get(device_id)
    except DeviceNotFoundError as error:
        route_logger.warning("domain_error", error_type="DeviceNotFoundError", status_code=404, device_id=device_id)
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get(
    "/devices/{device_id}/probe",
    response_model=DeviceProbeResponse,
    responses={404: {"description": "Device not found"}},
)
async def probe_device(device_id: str, db: Session | None = Depends(get_request_db, scope="function")):
    try:
        await run_in_threadpool(get_service(db).get, device_id)
    except DeviceNotFoundError as error:
        route_logger.warning("domain_error", error_type="DeviceNotFoundError", status_code=404, device_id=device_id)
        raise HTTPException(status_code=404, detail=str(error)) from error
    return await simulate_device_probe(device_id)


@router.patch(
    "/devices/{device_id}/status",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found"}},
)
def update_status(device_id: str, update: StatusUpdate, db: Session | None = Depends(get_request_db, scope="function")):
    try:
        return get_service(db).update_status(device_id, update.status)
    except DeviceNotFoundError as error:
        route_logger.warning("domain_error", error_type="DeviceNotFoundError", status_code=404, device_id=device_id)
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get("/alerts", response_model=list[AlertResponse])
def list_alerts(db: Session | None = Depends(get_request_db, scope="function")):
    return get_service(db).list_alerts()


@router.get("/health")
async def health():
    return {"status": "ok"}