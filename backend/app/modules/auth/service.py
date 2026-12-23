import re
import secrets
import uuid
from datetime import timedelta

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.errors import ApiError
from app.core.security import (
    generate_opaque_token,
    hash_otp,
    hash_password,
    hash_token,
    sign_access_token,
    utc_now_naive,
    verify_otp_hash,
    verify_password,
)
from app.models import Role, User
from app.modules.auth.repository import AuthRepository
from app.modules.shop.repository import ShopRepository
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    RequestOtpRequest,
    VerifyOtpRequest,
)

logger = structlog.get_logger(__name__)
_INDIAN_MOBILE_RE = re.compile(r"^[6-9]\d{9}$")


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = AuthRepository(db)
        self.shop_repo = ShopRepository(db)

    async def register(self, dto: RegisterRequest) -> dict[str, str]:
        if await self.repo.find_user_by_phone(dto.phone):
            raise ApiError(
                status=409,
                code="PHONE_EXISTS",
                title="Conflict",
                detail="An account with this phone number already exists.",
            )

        if dto.email and await self.repo.find_user_by_email(dto.email):
            raise ApiError(
                status=409,
                code="EMAIL_EXISTS",
                title="Conflict",
                detail="An account with this email already exists.",
            )

        password_hash = hash_password(dto.password) if dto.password else None
        user = await self.repo.create_user(
            name=dto.name,
            phone=dto.phone,
            email=dto.email,
            password_hash=password_hash,
            role=Role(dto.role),
        )

        if dto.role == "SHOPKEEPER":
            try:
                await self.shop_repo.ensure_shop_for_user(user.id)
            except Exception as exc:
                logger.error("default_shop_creation_failed", user_id=user.id, error=str(exc))

        return {"userId": user.id, "message": "Account created. Verify your phone to continue."}

    async def login(
        self,
        dto: LoginRequest,
        *,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> dict[str, str | int]:
        raw = dto.identifier.strip()
        user: User | None = None

        if "@" in raw:
            user = await self.repo.find_user_by_email(raw)
        else:
            candidates = [raw]
            if _INDIAN_MOBILE_RE.match(raw):
                candidates.append(f"+91{raw}")
            elif raw.startswith("+91"):
                candidates.append(raw[3:])

            for phone in candidates:
                user = await self.repo.find_user_by_phone(phone)
                if user is not None:
                    break

        if user is None or not user.password_hash:
            raise ApiError(
                status=401,
                code="INVALID_CREDENTIALS",
                title="Unauthorized",
                detail="Invalid phone/email or password.",
            )

        if not verify_password(user.password_hash, dto.password):
            raise ApiError(
                status=401,
                code="INVALID_CREDENTIALS",
                title="Unauthorized",
                detail="Invalid phone/email or password.",
            )

        return await self._issue_tokens(user, user_agent=user_agent, ip_address=ip_address)

    async def request_otp(self, dto: RequestOtpRequest) -> dict[str, str | int]:
        otp = f"{secrets.randbelow(900000) + 100000}"
        otp_hash = hash_otp(otp)
        expires_at = utc_now_naive() + timedelta(minutes=10)

        user = await self.repo.find_user_by_phone(dto.phone)
        await self.repo.create_otp_token(
            phone=dto.phone,
            otp_hash=otp_hash,
            purpose=dto.purpose,
            expires_at=expires_at,
            user_id=user.id if user else None,
        )

        if not settings.is_production:
            logger.info("dev_otp_generated", phone=dto.phone, otp=otp)

        return {"message": "OTP sent successfully.", "expiresIn": 600}

    async def verify_otp(
        self,
        dto: VerifyOtpRequest,
        *,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> dict[str, str | int]:
        record = await self.repo.find_valid_otp(dto.phone, dto.purpose)
        if record is None:
            raise ApiError(
                status=401,
                code="OTP_INVALID",
                title="Unauthorized",
                detail="OTP is invalid or expired.",
            )

        if not verify_otp_hash(dto.otp, record.otp_hash):
            await self.repo.increment_otp_attempts(record.id)
            raise ApiError(
                status=401,
                code="OTP_INVALID",
                title="Unauthorized",
                detail="OTP is incorrect.",
            )

        await self.repo.mark_otp_used(record.id)

        user = await self.repo.find_user_by_phone(dto.phone)
        if user is None:
            user = await self.repo.create_user(
                name=dto.phone,
                phone=dto.phone,
                role=Role.CUSTOMER,
            )

        if not user.is_verified:
            await self.repo.update_user(user.id, is_verified=True)

        return await self._issue_tokens(user, user_agent=user_agent, ip_address=ip_address)

    async def refresh(
        self,
        raw_token: str,
        *,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> dict[str, str | int]:
        token_hash = hash_token(raw_token)
        record = await self.repo.find_refresh_token(token_hash)

        if record is None:
            raise ApiError(
                status=401,
                code="TOKEN_INVALID",
                title="Unauthorized",
                detail="Refresh token not found.",
            )

        if record.is_revoked or record.expires_at < utc_now_naive():
            await self.repo.revoke_token_family(record.family)
            raise ApiError(
                status=401,
                code="TOKEN_REUSE",
                title="Unauthorized",
                detail="Possible token theft detected. Please log in again.",
            )

        await self.repo.revoke_refresh_token(record.id)
        user = await self.repo.find_user_by_id(record.user_id)
        if user is None or not user.is_active:
            raise ApiError(
                status=401,
                code="USER_INACTIVE",
                title="Unauthorized",
                detail="Account is inactive.",
            )

        return await self._issue_tokens(
            user,
            user_agent=user_agent,
            ip_address=ip_address,
            existing_family=record.family,
        )

    async def logout(self, raw_token: str) -> None:
        token_hash = hash_token(raw_token)
        record = await self.repo.find_refresh_token(token_hash)
        if record is not None:
            await self.repo.revoke_token_family(record.family)

    async def _issue_tokens(
        self,
        user: User,
        *,
        user_agent: str | None = None,
        ip_address: str | None = None,
        existing_family: str | None = None,
    ) -> dict[str, str | int]:
        role_value = user.role.value if hasattr(user.role, "value") else str(user.role)
        access_token = sign_access_token(user_id=user.id, role=role_value, name=user.name)

        raw_refresh = generate_opaque_token()
        token_hash = hash_token(raw_refresh)
        family = existing_family or str(uuid.uuid4())
        expires_at = utc_now_naive() + timedelta(seconds=settings.refresh_expiry_seconds)

        await self.repo.create_refresh_token(
            user_id=user.id,
            token_hash=token_hash,
            family=family,
            expires_at=expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
        )

        return {
            "accessToken": access_token,
            "rawRefresh": raw_refresh,
            "expiresIn": settings.access_expiry_seconds,
        }
