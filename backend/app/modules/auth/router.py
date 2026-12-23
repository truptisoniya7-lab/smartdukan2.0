from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.dependencies.auth import TokenUser, get_current_user
from app.modules.auth.service import AuthService
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    RequestOtpRequest,
    VerifyOtpRequest,
)

router = APIRouter(prefix="/auth", tags=["auth"])

REFRESH_COOKIE = "sd_refresh"
REFRESH_COOKIE_PATH = "/api/v1/auth"
REFRESH_MAX_AGE = 30 * 24 * 60 * 60


def _set_refresh_cookie(response: Response, raw_token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=raw_token,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=REFRESH_MAX_AGE,
        path=REFRESH_COOKIE_PATH,
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(key=REFRESH_COOKIE, path=REFRESH_COOKIE_PATH)


@router.post("/register", status_code=201)
async def register(
    dto: RegisterRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str]:
    return await AuthService(db).register(dto)


@router.post("/login")
async def login(
    dto: LoginRequest,
    request: Request,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str | int]:
    result = await AuthService(db).login(
        dto,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )
    _set_refresh_cookie(response, str(result["rawRefresh"]))
    return {"accessToken": result["accessToken"], "expiresIn": result["expiresIn"]}


@router.post("/otp/request")
async def request_otp(
    dto: RequestOtpRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str | int]:
    return await AuthService(db).request_otp(dto)


@router.post("/otp/verify")
async def verify_otp(
    dto: VerifyOtpRequest,
    request: Request,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str | int]:
    result = await AuthService(db).verify_otp(
        dto,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )
    _set_refresh_cookie(response, str(result["rawRefresh"]))
    return {"accessToken": result["accessToken"], "expiresIn": result["expiresIn"]}


@router.post("/refresh", response_model=None)
async def refresh(
    request: Request,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Response | dict[str, str | int]:
    raw_token = request.cookies.get(REFRESH_COOKIE)
    if not raw_token:
        return JSONResponse(
            status_code=401,
            content={"code": "TOKEN_MISSING", "detail": "No refresh token cookie."},
        )

    result = await AuthService(db).refresh(
        raw_token,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )
    _set_refresh_cookie(response, str(result["rawRefresh"]))
    return {"accessToken": result["accessToken"], "expiresIn": result["expiresIn"]}


@router.post("/logout", status_code=204)
async def logout(
    request: Request,
    _user: Annotated[TokenUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Response:
    raw_token = request.cookies.get(REFRESH_COOKIE)
    if raw_token:
        await AuthService(db).logout(raw_token)
    response = Response(status_code=204)
    _clear_refresh_cookie(response)
    return response
