import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.security import utc_now_naive


def _uuid() -> str:
    return str(uuid.uuid4())


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    icon_url: Mapped[str | None] = mapped_column("iconUrl", String, nullable=True)
    parent_id: Mapped[str | None] = mapped_column(
        "parentId", String, ForeignKey("categories.id"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column("isActive", Boolean, default=True, nullable=False)

    products: Mapped[list["Product"]] = relationship(back_populates="category")
    shops: Mapped[list["ShopCategory"]] = relationship(back_populates="category")


class Shop(Base):
    __tablename__ = "shops"
    __table_args__ = (
        Index("shops_latitude_longitude_idx", "latitude", "longitude"),
        Index("shops_city_isActive_idx", "city", "isActive"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(
        "ownerId", String, ForeignKey("users.id"), unique=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str | None] = mapped_column(String, nullable=True)
    address: Mapped[str] = mapped_column(String, nullable=False)
    city: Mapped[str] = mapped_column(String, nullable=False)
    pincode: Mapped[str] = mapped_column(String, nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    delivery_radius_km: Mapped[float] = mapped_column(
        "deliveryRadiusKm", Float, default=5.0, nullable=False
    )
    phone: Mapped[str] = mapped_column(String, nullable=False)
    opening_time: Mapped[str] = mapped_column(
        "openingTime", String, default="09:00", nullable=False
    )
    closing_time: Mapped[str] = mapped_column(
        "closingTime", String, default="21:00", nullable=False
    )
    is_open: Mapped[bool] = mapped_column("isOpen", Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column("isActive", Boolean, default=True, nullable=False)
    logo_url: Mapped[str | None] = mapped_column("logoUrl", String, nullable=True)
    banner_url: Mapped[str | None] = mapped_column("bannerUrl", String, nullable=True)
    rating: Mapped[float] = mapped_column(Float, default=5.0, nullable=False)
    total_orders: Mapped[int] = mapped_column("totalOrders", Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        "createdAt", DateTime(timezone=False), default=utc_now_naive, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        "updatedAt",
        DateTime(timezone=False),
        default=utc_now_naive,
        onupdate=utc_now_naive,
        nullable=False,
    )

    owner: Mapped["User"] = relationship(back_populates="shop")
    categories: Mapped[list["ShopCategory"]] = relationship(
        back_populates="shop", cascade="all, delete-orphan"
    )
    products: Mapped[list["Product"]] = relationship(
        back_populates="shop", cascade="all, delete-orphan"
    )
    inventory: Mapped[list["InventoryItem"]] = relationship(
        back_populates="shop", cascade="all, delete-orphan"
    )
    alerts: Mapped[list["ShopAlert"]] = relationship(
        back_populates="shop", cascade="all, delete-orphan"
    )


class ShopCategory(Base):
    __tablename__ = "shop_categories"

    shop_id: Mapped[str] = mapped_column(
        "shopId", String, ForeignKey("shops.id", ondelete="CASCADE"), primary_key=True
    )
    category_id: Mapped[str] = mapped_column(
        "categoryId", String, ForeignKey("categories.id"), primary_key=True
    )

    shop: Mapped[Shop] = relationship(back_populates="categories")
    category: Mapped[Category] = relationship(back_populates="shops")
