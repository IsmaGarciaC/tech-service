from datetime import datetime
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.core.api import Limit, Offset, PositiveId

OrderText = Annotated[str, Field(pattern=r"^[^\x00]*$")]


class WorkOrderStatus(StrEnum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    READY = "ready"
    DELIVERED = "delivered"


class WorkOrderCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    device_id: Annotated[PositiveId, Field(strict=True)]
    problem_description: Annotated[OrderText, Field(min_length=1)]


class WorkOrderUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    technician_notes: OrderText | None = None


class WorkOrderStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: WorkOrderStatus


class WorkOrderRead(WorkOrderCreate):
    model_config = ConfigDict(
        from_attributes=True, json_schema_serialization_defaults_required=True
    )

    id: PositiveId
    status: WorkOrderStatus
    technician_notes: str | None
    created_at: datetime
    delivered_at: datetime | None


class WorkOrderListParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: WorkOrderStatus | None = None
    customer_id: PositiveId | None = None
    device_id: PositiveId | None = None
    limit: Limit = 20
    offset: Offset = 0
