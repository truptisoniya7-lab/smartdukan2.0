from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, Header

from app.core.errors import ApiError
from app.core.security import decode_access_token


@dataclass(frozen=True)
class TokenUser:
    sub: str
    role: str
    name: str
    iat: int
    exp: int


async def get_current_user(
    authorization: Annotated[str | None, Header()] = None,
) -> TokenUser:
    if not authorization or not authorization.startswith("Bearer "):
        raise ApiError(
            status=401,
            code="UNAUTHORIZED",
            title="Unauthorized",
            detail="Missing or invalid Authorization header.",
        )

    token = authorization[7:]
    try:
        payload = decode_access_token(token)
        return TokenUser(
            sub=str(payload["sub"]),
            role=str(payload["role"]),
            name=str(payload["name"]),
            iat=int(payload["iat"]),
            exp=int(payload["exp"]),
        )
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise ApiError(
            status=401,
            code="TOKEN_EXPIRED",
            title="Unauthorized",
            detail="Access token is invalid or expired.",
        ) from exc


def require_roles(*roles: str) -> Callable[..., TokenUser]:
    async def dependency(user: Annotated[TokenUser, Depends(get_current_user)]) -> TokenUser:
        if user.role not in roles:
            raise ApiError(
                status=403,
                code="FORBIDDEN",
                title="Forbidden",
                detail="You do not have permission to access this resource.",
            )
        return user

    return dependency


require_customer = require_roles("CUSTOMER")
require_shopkeeper = require_roles("SHOPKEEPER")
require_rider = require_roles("RIDER")
require_admin = require_roles("ADMIN")
