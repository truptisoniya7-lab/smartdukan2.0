from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import Field, field_serializer

from app.schemas.base import CamelModel
from app.schemas.shop import CategorySummary


class CreateProductRequest(CamelModel):
    sku: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=250)
    description: str | None = Field(default=None, max_length=2000)
    category_id: str
    mrp: float = Field(gt=0)
    sell_price: float = Field(gt=0)
    unit: str = Field(max_length=50)
    hsn: str | None = Field(default=None, max_length=20)
    is_active: bool = True


class UpdateProductRequest(CamelModel):
    sku: str | None = Field(default=None, min_length=1, max_length=100)
    name: str | None = Field(default=None, min_length=1, max_length=250)
    description: str | None = Field(default=None, max_length=2000)
    category_id: str | None = None
    mrp: float | None = Field(default=None, gt=0)
    sell_price: float | None = Field(default=None, gt=0)
    unit: str | None = Field(default=None, max_length=50)
    hsn: str | None = Field(default=None, max_length=20)
    is_active: bool | None = None


class InventorySummary(CamelModel):
    id: str | None = None
    available_qty: int
    reserved_qty: int | None = None
    reorder_point: int
    safety_stock: int | None = None


class ProductOut(CamelModel):
    id: str
    shop_id: str
    category_id: str
    sku: str
    name: str
    description: str | None = None
    mrp: Decimal
    sell_price: Decimal
    unit: str
    hsn: str | None = None
    image_url: str | None = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    category: CategorySummary | None = None
    inventory: Any | None = None

    @field_serializer("mrp", "sell_price")
    def serialize_decimal(self, v: Decimal) -> float:
        return float(v)
