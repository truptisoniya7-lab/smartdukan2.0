from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import Field, field_serializer

from app.schemas.base import CamelModel


class UpdateInventoryRequest(CamelModel):
    available_qty: int = Field(ge=0)
    reorder_point: int | None = Field(default=None, ge=0)
    safety_stock: int | None = Field(default=None, ge=0)


class AddStockBatchRequest(CamelModel):
    product_id: str
    qty: int = Field(gt=0)
    cost_price: float = Field(gt=0)
    expiry_date: datetime | None = None


class StockBatchOut(CamelModel):
    id: str
    inventory_id: str
    qty: int
    cost_price: Decimal
    expiry_date: datetime | None = None
    received_at: datetime

    @field_serializer("cost_price")
    def serialize_cost(self, v: Decimal) -> float:
        return float(v)


class ShopAlertOut(CamelModel):
    id: str
    shop_id: str
    type: str
    product_id: str | None = None
    message: str
    meta: dict[str, Any] | None = None
    is_read: bool
    created_at: datetime
