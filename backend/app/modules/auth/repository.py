from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import utc_now_naive
from app.models import OtpToken, RefreshToken, Role, User


class AuthRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def find_user_by_phone(self, phone: str) -> User | None:
        stmt = select(User).where(User.phone == phone)
        return await self.db.scalar(stmt)

    async def find_user_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email)
        return await self.db.scalar(stmt)

    async def find_user_by_id(self, user_id: str) -> User | None:
        stmt = select(User).where(User.id == user_id)
        return await self.db.scalar(stmt)

    async def create_user(
        self,
        *,
        name: str,
        phone: str,
        role: Role,
        email: str | None = None,
        password_hash: str | None = None,
    ) -> User:
        user = User(
            name=name,
            phone=phone,
            email=email,
            password_hash=password_hash,
            role=role,
        )
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def update_user(
        self,
        user_id: str,
        *,
        is_verified: bool | None = None,
        password_hash: str | None = None,
    ) -> User | None:
        user = await self.find_user_by_id(user_id)
        if user is None:
            return None
        if is_verified is not None:
            user.is_verified = is_verified
        if password_hash is not None:
            user.password_hash = password_hash
        await self.db.commit()
        await self.db.refresh(user)
        return user

    # ── OTP ──────────────────────────────────────────────────

    async def create_otp_token(
        self,
        *,
        phone: str,
        otp_hash: str,
        purpose: str,
        expires_at: datetime,
        user_id: str | None = None,
    ) -> OtpToken:
        record = OtpToken(
            phone=phone,
            otp_hash=otp_hash,
            purpose=purpose,
            expires_at=expires_at,
            user_id=user_id,
        )
        self.db.add(record)
        await self.db.commit()
        await self.db.refresh(record)
        return record

    async def find_valid_otp(self, phone: str, purpose: str) -> OtpToken | None:
        stmt = (
            select(OtpToken)
            .where(
                OtpToken.phone == phone,
                OtpToken.purpose == purpose,
                OtpToken.used.is_(False),
                OtpToken.expires_at > utc_now_naive(),
                OtpToken.attempts < 5,
            )
            .order_by(OtpToken.created_at.desc())
            .limit(1)
        )
        return await self.db.scalar(stmt)

    async def mark_otp_used(self, otp_id: str) -> None:
        await self.db.execute(update(OtpToken).where(OtpToken.id == otp_id).values(used=True))
        await self.db.commit()

    async def increment_otp_attempts(self, otp_id: str) -> None:
        await self.db.execute(
            update(OtpToken).where(OtpToken.id == otp_id).values(attempts=OtpToken.attempts + 1)
        )
        await self.db.commit()

    # ── Refresh Tokens ────────────────────────────────────────

    async def create_refresh_token(
        self,
        *,
        user_id: str,
        token_hash: str,
        family: str,
        expires_at: datetime,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> RefreshToken:
        record = RefreshToken(
            user_id=user_id,
            token_hash=token_hash,
            family=family,
            expires_at=expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
        )
        self.db.add(record)
        await self.db.commit()
        await self.db.refresh(record)
        return record

    async def find_refresh_token(self, token_hash: str) -> RefreshToken | None:
        stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        return await self.db.scalar(stmt)

    async def revoke_refresh_token(self, token_id: str) -> None:
        await self.db.execute(
            update(RefreshToken).where(RefreshToken.id == token_id).values(is_revoked=True)
        )
        await self.db.commit()

    async def revoke_token_family(self, family: str) -> None:
        await self.db.execute(
            update(RefreshToken).where(RefreshToken.family == family).values(is_revoked=True)
        )
        await self.db.commit()
