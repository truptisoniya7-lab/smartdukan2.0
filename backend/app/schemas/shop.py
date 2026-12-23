from datetime import datetime

from pydantic import Field

from app.schemas.base import CamelModel

PHONE_REGEX = r"^\+91[6-9]\d{9}$"
TIME_REGEX = r"^\d{2}:\d{2}$"


class CreateShopRequest(CamelModel):
    name: str = Field(min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    address: str = Field(min_length=5, max_length=500)
    city: str = Field(min_length=2, max_length=100)
    pincode: str = Field(pattern=r"^\d{6}$")
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    delivery_radius_km: float = Field(default=5.0, ge=0.5, le=10.0)
    phone: str = Field(pattern=PHONE_REGEX)
    opening_time: str = Field(default="09:00", pattern=TIME_REGEX)
    closing_time: str = Field(default="21:00", pattern=TIME_REGEX)
    categories: list[str] = Field(min_length=1)


class UpdateShopRequest(CamelModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    address: str | None = Field(default=None, min_length=5, max_length=500)
    city: str | None = Field(default=None, min_length=2, max_length=100)
    pincode: str | None = Field(default=None, pattern=r"^\d{6}$")
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    delivery_radius_km: float | None = Field(default=None, ge=0.5, le=10.0)
    phone: str | None = Field(default=None, pattern=PHONE_REGEX)
    opening_time: str | None = Field(default=None, pattern=TIME_REGEX)
    closing_time: str | None = Field(default=None, pattern=TIME_REGEX)
    categories: list[str] | None = Field(default=None, min_length=1)


class CategorySummary(CamelModel):
    id: str
    name: str
    slug: str
    icon_url: str | None = None
    parent_id: str | None = None
    is_active: bool


class ShopCategoryOut(CamelModel):
    shop_id: str
    category_id: str
    category: CategorySummary


class ShopOut(CamelModel):
    id: str
    owner_id: str
    name: str
    description: str | None = None
    address: str
    city: str
    pincode: str
    latitude: float
    longitude: float
    delivery_radius_km: float
    phone: str
    opening_time: str
    closing_time: str
    is_open: bool
    is_active: bool
    logo_url: str | None = None
    banner_url: str | None = None
    rating: float
    total_orders: int
    created_at: datetime
    updated_at: datetime
    categories: list[ShopCategoryOut] = []
