import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.security import utc_now_naive
from app.models.enums import Role


def _uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        Index("users_phone_idx", "phone"),
        Index("users_email_idx", "email"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    phone: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String, unique=True, nullable=True)
    password_hash: Mapped[str | None] = mapped_column("passwordHash", String, nullable=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    role: Mapped[Role] = mapped_column(
        Enum(Role, name="Role", create_type=False),
        default=Role.CUSTOMER,
        nullable=False,
    )
    is_verified: Mapped[bool] = mapped_column("isVerified", Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column("isActive", Boolean, default=True, nullable=False)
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

    shop: Mapped["Shop | None"] = relationship(back_populates="owner", uselist=False)
    rider_profile: Mapped["RiderProfile | None"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    otp_tokens: Mapped[list["OtpToken"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    refresh_tokens: Mapped[list["RefreshToken"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class OtpToken(Base):
    __tablename__ = "otp_tokens"
    __table_args__ = (
        Index("otp_tokens_phone_purpose_used_idx", "phone", "purpose", "used"),
        Index("otp_tokens_expiresAt_idx", "expiresAt"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    user_id: Mapped[str | None] = mapped_column(
        "userId", String, ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    phone: Mapped[str] = mapped_column(String, nullable=False)
    otp_hash: Mapped[str] = mapped_column("otpHash", String, nullable=False)
    purpose: Mapped[str] = mapped_column(String, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        "expiresAt", DateTime(timezone=False), nullable=False
    )
    used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        "createdAt", DateTime(timezone=False), default=utc_now_naive, nullable=False
    )

    user: Mapped[User | None] = relationship(back_populates="otp_tokens")


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    __table_args__ = (
        Index("refresh_tokens_tokenHash_idx", "tokenHash"),
        Index("refresh_tokens_userId_family_idx", "userId", "family"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        "userId", String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    token_hash: Mapped[str] = mapped_column("tokenHash", String, unique=True, nullable=False)
    family: Mapped[str] = mapped_column(String, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        "expiresAt", DateTime(timezone=False), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        "createdAt", DateTime(timezone=False), default=utc_now_naive, nullable=False
    )
    is_revoked: Mapped[bool] = mapped_column("isRevoked", Boolean, default=False, nullable=False)
    user_agent: Mapped[str | None] = mapped_column("userAgent", String, nullable=True)
    ip_address: Mapped[str | None] = mapped_column("ipAddress", String, nullable=True)

    user: Mapped[User] = relationship(back_populates="refresh_tokens")


class RiderProfile(Base):
    __tablename__ = "rider_profiles"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        "userId", String, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    vehicle_type: Mapped[str] = mapped_column(
        "vehicleType", String, default="two-wheeler", nullable=False
    )
    vehicle_no: Mapped[str | None] = mapped_column("vehicleNo", String, nullable=True)
    is_available: Mapped[bool] = mapped_column("isAvailable", Boolean, default=False, nullable=False)
    rating: Mapped[float] = mapped_column(Float, default=5.0, nullable=False)
    active_load: Mapped[int] = mapped_column("activeLoad", Integer, default=0, nullable=False)
    total_deliveries: Mapped[int] = mapped_column(
        "totalDeliveries", Integer, default=0, nullable=False
    )
    acceptance_rate: Mapped[float] = mapped_column(
        "acceptanceRate", Float, default=1.0, nullable=False
    )
    locality: Mapped[str | None] = mapped_column(String, nullable=True)
    city: Mapped[str | None] = mapped_column(String, nullable=True)
    is_verified: Mapped[bool] = mapped_column("isVerified", Boolean, default=False, nullable=False)

    user: Mapped[User] = relationship(back_populates="rider_profile")
