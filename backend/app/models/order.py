import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.security import utc_now_naive
from app.models.enums import OrderStatus


def _uuid() -> str:
    return str(uuid.uuid4())


class Order(Base):
    """Minimal Order model mapped to Prisma's orders table (used for counts/metrics)."""

    __tablename__ = "orders"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    code: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    customer_id: Mapped[str] = mapped_column(
        "customerId", String, ForeignKey("users.id"), nullable=False
    )
    shop_id: Mapped[str] = mapped_column("shopId", String, ForeignKey("shops.id"), nullable=False)
    status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus, name="OrderStatus", create_type=False),
        default=OrderStatus.DRAFT,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        "createdAt", DateTime(timezone=False), default=utc_now_naive, nullable=False
    )
