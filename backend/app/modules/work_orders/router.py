from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.core.api import Database, PositiveId
from app.modules.work_orders import service
from app.modules.work_orders.models import WorkOrder
from app.modules.work_orders.schemas import (
    WorkOrderCreate,
    WorkOrderListParams,
    WorkOrderRead,
    WorkOrderStatusUpdate,
    WorkOrderUpdate,
)

router = APIRouter(prefix="/work-orders", tags=["work-orders"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=WorkOrderRead,
    responses={404: {"description": "Device not found"}},
)
def create_work_order(data: WorkOrderCreate, db: Database) -> WorkOrder:
    order = service.create_work_order(db, data)
    if order is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Device not found")
    return order


@router.get("", response_model=list[WorkOrderRead])
def list_work_orders(
    db: Database, params: Annotated[WorkOrderListParams, Query()]
) -> Sequence[WorkOrder]:
    return service.list_work_orders(db, params)


def require_work_order(order: WorkOrder | None) -> WorkOrder:
    if order is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Work order not found")
    return order


@router.get("/{id}", response_model=WorkOrderRead, responses={404: {}})
def get_work_order(id: PositiveId, db: Database) -> WorkOrder:
    return require_work_order(service.get_work_order(db, id))


@router.patch("/{id}", response_model=WorkOrderRead, responses={404: {}})
def update_work_order(id: PositiveId, data: WorkOrderUpdate, db: Database) -> WorkOrder:
    return require_work_order(service.update_work_order(db, id, data))


@router.patch(
    "/{id}/status", response_model=WorkOrderRead, responses={404: {}, 409: {}}
)
def change_status(
    id: PositiveId, data: WorkOrderStatusUpdate, db: Database
) -> WorkOrder:
    try:
        return require_work_order(service.change_status(db, id, data.status))
    except service.InvalidStatusTransition as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
