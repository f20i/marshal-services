from fastapi import APIRouter, Depends, HTTPException, Query, Body, Response, Path
from sqlalchemy.orm import Session
from typing import Callable
from marshal_database import DeviceSchema
from marshal_data import DeviceDataService

from deps import get_session_factory

router = APIRouter(prefix="/v1", tags=["devices"])

@router.get("/devices")
def list_devices(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    session_factory: Callable[[], Session] = Depends(get_session_factory),
):
    device_data_service = DeviceDataService()
    session = session_factory()
    items, total = device_data_service.list_devices(
        session,
        limit=limit,
        offset=offset,
    )
    session.close()
    return {
        "items": [DeviceSchema.model_validate(item).model_dump() for item in items],
        "total": total,
    }


@router.get("/devices/{device_id}")
def get_device(
    device_id: str = Path(...),
    session_factory: Callable[[], Session] = Depends(get_session_factory),
):
    session = session_factory()
    device_data_service = DeviceDataService()
    device = device_data_service.get_device_by_id(
        session,
        device_id,
    )
    if device is None:
        session.close()
        raise HTTPException(status_code=404, detail="Device not found")
    session.close()
    return DeviceSchema.model_validate(device).model_dump()

@router.patch("/devices/{device_id}")
def update_device(
    device_id: str = Path(...),
    name: str | None = Body(default=None),
    description: str | None = Body(default=None),
    session_factory: Callable[[], Session] = Depends(get_session_factory),
):
    session = session_factory()
    device_data_service = DeviceDataService()
    device = device_data_service.update_device(
        session,
        device_id,
        name=name,
        description=description,
    )
    session.commit()
    session.close()
    return DeviceSchema.model_validate(device).model_dump()