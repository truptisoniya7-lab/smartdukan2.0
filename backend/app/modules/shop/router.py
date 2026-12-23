from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.dependencies.auth import TokenUser, require_shopkeeper
from app.modules.shop.service import ShopService
from app.schemas.shop import CreateShopRequest, UpdateShopRequest

router = APIRouter(prefix="/shops", tags=["shops"])


@router.get("")
@router.get("/")
async def get_nearby_shops(
    lat: Annotated[float, Query(ge=-90, le=90)],
    lng: Annotated[float, Query(ge=-180, le=180)],
    db: Annotated[AsyncSession, Depends(get_db)],
    radius: Annotated[float, Query(ge=0.5, le=20)] = 5.0,
    cursor: str | None = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> dict[str, Any]:
    return await ShopService(db).get_nearby(
        lat=lat, lng=lng, radius=radius, cursor=cursor, limit=limit
    )


@router.get("/me/shop")
async def get_own_shop(
    user: Annotated[TokenUser, Depends(require_shopkeeper)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    return await ShopService(db).get_own_shop(user.sub)


@router.get("/{shop_id}")
async def get_shop_by_id(
    shop_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    return await ShopService(db).get_by_id(shop_id)


@router.post("", status_code=201)
@router.post("/", status_code=201)
async def create_shop(
    dto: CreateShopRequest,
    user: Annotated[TokenUser, Depends(require_shopkeeper)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    return await ShopService(db).create(user.sub, dto)


@router.patch("/me")
async def update_own_shop(
    dto: UpdateShopRequest,
    user: Annotated[TokenUser, Depends(require_shopkeeper)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    return await ShopService(db).update(user.sub, dto)
