from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config import REPOSITORY_BACKEND
from app.db.session import get_db
from app.models import AlertResponse, DeviceCreate, DeviceResponse, StatusUpdate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.repositories.mysql_device_repository import MySqlDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)

router = APIRouter()
repository = InMemoryDeviceRepository()
service = DeviceService(repository)


def get_service(db: Session = Depends(get_db)) -> DeviceService:
    if REPOSITORY_BACKEND == "mysql":
        return DeviceService(MySqlDeviceRepository(db))
    return service


@router.post(
    "/devices",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "Device ID already exists"}},
)
async def register_device(device: DeviceCreate, db: Session = Depends(get_db)):
    try:
        return get_service(db).register(device)
    except DeviceAlreadyExistsError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@router.get("/devices", response_model=list[DeviceResponse])
async def list_devices(db: Session = Depends(get_db)):
    return get_service(db).list()


@router.get(
    "/devices/{device_id}",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found"}},
)
async def get_device(device_id: str, db: Session = Depends(get_db)):
    try:
        return get_service(db).get(device_id)
    except DeviceNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.patch(
    "/devices/{device_id}/status",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found"}},
)
async def update_status(device_id: str, update: StatusUpdate, db: Session = Depends(get_db)):
    try:
        return get_service(db).update_status(device_id, update.status)
    except DeviceNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get("/alerts", response_model=list[AlertResponse])
async def list_alerts(db: Session = Depends(get_db)):
    return get_service(db).list_alerts()


@router.get("/health")
async def health():
    return {"status": "ok"}