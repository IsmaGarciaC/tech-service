from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.modules.devices.models import Device
from app.modules.work_orders.models import WorkOrder
from app.modules.work_orders.schemas import (
    WorkOrderCreate,
    WorkOrderListParams,
    WorkOrderStatus,
    WorkOrderUpdate,
)

NEXT_STATUS = {
    WorkOrderStatus.PENDING: WorkOrderStatus.IN_PROGRESS,
    WorkOrderStatus.IN_PROGRESS: WorkOrderStatus.READY,
    WorkOrderStatus.READY: WorkOrderStatus.DELIVERED,
}


class InvalidStatusTransition(ValueError):
    pass


def create_work_order(db: Session, data: WorkOrderCreate) -> WorkOrder | None:
    try:
        device = select(Device.id).where(Device.id == data.device_id)
        if db.scalar(device.with_for_update(read=True, key_share=True)) is None:
            db.rollback()
            return None
        order = WorkOrder(**data.model_dump())
        db.add(order)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise
    return order


def list_work_orders(db: Session, params: WorkOrderListParams) -> Sequence[WorkOrder]:
    query = select(WorkOrder)
    if params.customer_id is not None:
        query = query.join(Device).where(Device.customer_id == params.customer_id)
    if params.device_id is not None:
        query = query.where(WorkOrder.device_id == params.device_id)
    if params.status is not None:
        query = query.where(WorkOrder.status == params.status)
    return db.scalars(
        query.order_by(WorkOrder.created_at.desc(), WorkOrder.id.desc())
        .limit(params.limit)
        .offset(params.offset)
    ).all()


def get_work_order(db: Session, order_id: int) -> WorkOrder | None:
    return db.get(WorkOrder, order_id)


def update_work_order(
    db: Session, order_id: int, data: WorkOrderUpdate
) -> WorkOrder | None:
    try:
        order = db.get(
            WorkOrder, order_id, with_for_update=True, populate_existing=True
        )
        if order is not None:
            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(order, field, value)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise
    return order


def change_status(
    db: Session, order_id: int, status: WorkOrderStatus
) -> WorkOrder | None:
    try:
        # Serialize changes and re-read the state after acquiring the row lock.
        order = db.get(
            WorkOrder, order_id, with_for_update=True, populate_existing=True
        )
        if order is not None:
            if NEXT_STATUS.get(order.status) != status:
                raise InvalidStatusTransition(
                    f"Cannot transition from {order.status} to {status}"
                )
            order.status = status
            if status == WorkOrderStatus.DELIVERED:
                order.delivered_at = datetime.now(UTC)
        db.commit()
    except SQLAlchemyError, InvalidStatusTransition:
        db.rollback()
        raise
    return order
