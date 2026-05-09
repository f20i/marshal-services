from uuid import UUID
from datetime import datetime
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from marshal_database import Device, with_deleted_filter

class DeviceDataService:
    def list_devices(
        self,
        session: Session,
        *,
        limit: int = 100,
        offset: int = 0,
        include_deleted: bool = False,
    ) -> tuple[list[Device], int]:
        total_stmt = with_deleted_filter(
            select(func.count()).select_from(Device),
            Device,
            include_deleted,
        )
        total = session.scalar(total_stmt)
        rows = session.scalars(
            with_deleted_filter(
                select(Device)
                .order_by(Device.created_at.desc())
                .offset(offset)
                .limit(limit),
                Device,
                include_deleted,
            )
        )
        return list(rows), int(total or 0)


    def get_device_by_id(
        self,
        session: Session,
        device_id: UUID,
        *,
        include_deleted: bool = False,
    ) -> Device | None:
        rows = session.scalars(
            with_deleted_filter(
                select(Device)
                .where(Device.id == device_id),
                Device,
                include_deleted,
            )
        )
        return rows.one_or_none()

    def update_device(
        self,
        session: Session,
        device_id: str,
        *,
        name: str | None = None,
        description: str | None = None,
    ) -> Device | None:
        device = session.scalars(
            with_deleted_filter(
                select(Device)
                .where(Device.id == device_id),
                Device,
                include_deleted=False,
            )
        ).one_or_none()
        if device is None:
            return None
        device.name = device.name if name is None else name
        device.description = device.description if description is None else description
        device.updated_at = datetime.now()
        return device