from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ApiError
from app.modules.inventory.repository import InventoryRepository
from app.modules.serializers import serialize_alert, serialize_batch, serialize_inventory
from app.modules.shop.repository import ShopRepository
from app.schemas.inventory import AddStockBatchRequest, UpdateInventoryRequest


class InventoryService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = InventoryRepository(db)
        self.shop_repo = ShopRepository(db)

    async def list_inventory(self, owner_id: str) -> list[dict[str, Any]]:
        shop = await self.shop_repo.ensure_shop_for_user(owner_id)
        items = await self.repo.list_by_shop(shop.id)
        return [
            serialize_inventory(item, include_batches=True, include_product=True)
            for item in items
        ]

    async def update_inventory(
        self, owner_id: str, product_id: str, dto: UpdateInventoryRequest
    ) -> dict[str, Any]:
        shop = await self.shop_repo.ensure_shop_for_user(owner_id)
        item = await self.repo.find_by_product(product_id, shop.id)
        if item is None:
            raise ApiError(
                status=404,
                code="INVENTORY_NOT_FOUND",
                title="Not Found",
                detail="Inventory item not found.",
            )
        updated = await self.repo.update(item.id, dto)
        return serialize_inventory(updated)

    async def add_stock_batch(
        self, owner_id: str, dto: AddStockBatchRequest
    ) -> dict[str, Any]:
        shop = await self.shop_repo.ensure_shop_for_user(owner_id)
        item = await self.repo.find_by_product(dto.product_id, shop.id)
        if item is None:
            raise ApiError(
                status=404,
                code="INVENTORY_NOT_FOUND",
                title="Not Found",
                detail="Inventory item not found.",
            )
        batch = await self.repo.add_batch(item.id, dto)
        return serialize_batch(batch)

    async def get_alerts(self, owner_id: str) -> list[dict[str, Any]]:
        shop = await self.shop_repo.ensure_shop_for_user(owner_id)
        alerts = await self.repo.get_alerts(shop.id)
        return [serialize_alert(a) for a in alerts]
