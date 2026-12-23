from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ApiError
from app.modules.serializers import serialize_shop
from app.modules.shop.repository import ShopRepository
from app.schemas.shop import CreateShopRequest, UpdateShopRequest


class ShopService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = ShopRepository(db)

    async def get_by_id(self, shop_id: str) -> dict[str, Any]:
        shop = await self.repo.find_by_id(shop_id)
        if shop is None:
            raise ApiError(
                status=404,
                code="SHOP_NOT_FOUND",
                title="Not Found",
                detail="Shop not found.",
            )
        return serialize_shop(shop)

    async def get_own_shop(self, owner_id: str) -> dict[str, Any]:
        shop = await self.repo.ensure_shop_for_user(owner_id)
        return serialize_shop(shop)

    async def create(self, owner_id: str, dto: CreateShopRequest) -> dict[str, Any]:
        existing = await self.repo.find_by_owner_id(owner_id)
        if existing is not None:
            raise ApiError(
                status=409,
                code="SHOP_EXISTS",
                title="Conflict",
                detail="You already have a shop.",
            )
        shop = await self.repo.create(owner_id, dto)
        return serialize_shop(shop)

    async def update(self, owner_id: str, dto: UpdateShopRequest) -> dict[str, Any]:
        shop = await self.repo.find_by_owner_id(owner_id)
        if shop is None:
            raise ApiError(
                status=404,
                code="SHOP_NOT_FOUND",
                title="Not Found",
                detail="Shop not found.",
            )
        updated = await self.repo.update(shop.id, dto)
        return serialize_shop(updated)

    async def get_nearby(
        self,
        *,
        lat: float,
        lng: float,
        radius: float,
        cursor: str | None = None,
        limit: int = 20,
    ) -> dict[str, Any]:
        return await self.repo.find_nearby(
            lat=lat, lng=lng, radius_km=radius, cursor=cursor, limit=limit
        )
