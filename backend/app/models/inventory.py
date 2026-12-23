import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.security import utc_now_naive
from app.models.enums import AlertType


def _uuid() -> str:
    return str(uuid.uuid4())


class InventoryItem(Base):
    __tablename__ = "inventory_items"
    __table_args__ = (
        Index("inventory_items_shopId_availableQty_idx", "shopId", "availableQty"),
        Index("inventory_items_shopId_reorderPoint_idx", "shopId", "reorderPoint"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    product_id: Mapped[str] = mapped_column(
        "productId",
        String,
        ForeignKey("products.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    shop_id: Mapped[str] = mapped_column(
        "shopId", String, ForeignKey("shops.id", ondelete="CASCADE"), nullable=False
    )
    available_qty: Mapped[int] = mapped_column("availableQty", Integer, default=0, nullable=False)
    reserved_qty: Mapped[int] = mapped_column("reservedQty", Integer, default=0, nullable=False)
    reorder_point: Mapped[int] = mapped_column("reorderPoint", Integer, default=0, nullable=False)
    safety_stock: Mapped[int] = mapped_column("safetyStock", Integer, default=0, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        "updatedAt",
        DateTime(timezone=False),
        default=utc_now_naive,
        onupdate=utc_now_naive,
        nullable=False,
    )

    product: Mapped["Product"] = relationship(back_populates="inventory")
    shop: Mapped["Shop"] = relationship(back_populates="inventory")
    batches: Mapped[list["StockBatch"]] = relationship(
        back_populates="inventory", cascade="all, delete-orphan"
    )


class StockBatch(Base):
    __tablename__ = "stock_batches"
    __table_args__ = (
        Index("stock_batches_inventoryId_idx", "inventoryId"),
        Index("stock_batches_expiryDate_idx", "expiryDate"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    inventory_id: Mapped[str] = mapped_column(
        "inventoryId", String, ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False
    )
    qty: Mapped[int] = mapped_column(Integer, nullable=False)
    cost_price: Mapped[Decimal] = mapped_column("costPrice", Numeric(10, 2), nullable=False)
    expiry_date: Mapped[datetime | None] = mapped_column(
        "expiryDate", DateTime(timezone=False), nullable=True
    )
    received_at: Mapped[datetime] = mapped_column(
        "receivedAt", DateTime(timezone=False), default=utc_now_naive, nullable=False
    )

    inventory: Mapped[InventoryItem] = relationship(back_populates="batches")


class ShopAlert(Base):
    __tablename__ = "shop_alerts"
    __table_args__ = (Index("shop_alerts_shopId_isRead_createdAt_idx", "shopId", "isRead", "createdAt"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    shop_id: Mapped[str] = mapped_column(
        "shopId", String, ForeignKey("shops.id", ondelete="CASCADE"), nullable=False
    )
    type: Mapped[AlertType] = mapped_column(
        Enum(AlertType, name="AlertType", create_type=False), nullable=False
    )
    product_id: Mapped[str | None] = mapped_column("productId", String, nullable=True)
    message: Mapped[str] = mapped_column(String, nullable=False)
    meta: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    is_read: Mapped[bool] = mapped_column("isRead", Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        "createdAt", DateTime(timezone=False), default=utc_now_naive, nullable=False
    )

    shop: Mapped["Shop"] = relationship(back_populates="alerts")
