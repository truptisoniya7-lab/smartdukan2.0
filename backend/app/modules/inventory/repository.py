from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import InventoryItem, Product, ShopAlert, StockBatch
from app.schemas.inventory import AddStockBatchRequest, UpdateInventoryRequest


class InventoryRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_by_shop(self, shop_id: str) -> list[InventoryItem]:
        stmt = (
            select(InventoryItem)
            .join(InventoryItem.product)
            .where(InventoryItem.shop_id == shop_id)
            .options(
                selectinload(InventoryItem.product).selectinload(Product.category),
                selectinload(InventoryItem.batches),
            )
            .order_by(Product.name.asc())
        )
        items = list((await self.db.scalars(stmt)).all())
        for item in items:
            item.batches.sort(
                key=lambda b: (b.expiry_date is None, b.expiry_date or b.received_at)
            )
        return items

    async def find_by_product(self, product_id: str, shop_id: str) -> InventoryItem | None:
        stmt = (
            select(InventoryItem)
            .where(InventoryItem.product_id == product_id, InventoryItem.shop_id == shop_id)
            .options(
                selectinload(InventoryItem.product),
                selectinload(InventoryItem.batches),
            )
        )
        return await self.db.scalar(stmt)

    async def update(self, item_id: str, dto: UpdateInventoryRequest) -> InventoryItem:
        item = await self.db.scalar(select(InventoryItem).where(InventoryItem.id == item_id))
        assert item is not None

        updates = dto.model_dump(exclude_unset=True)
        for key, value in updates.items():
            setattr(item, key, value)

        await self.db.commit()
        await self.db.refresh(item)
        return item

    async def add_batch(
        self, inventory_id: str, dto: AddStockBatchRequest
    ) -> StockBatch:
        expiry = dto.expiry_date.replace(tzinfo=None) if dto.expiry_date else None
        batch = StockBatch(
            inventory_id=inventory_id,
            qty=dto.qty,
            cost_price=Decimal(str(dto.cost_price)),
            expiry_date=expiry,
        )
        item = await self.db.scalar(
            select(InventoryItem).where(InventoryItem.id == inventory_id).with_for_update()
        )
        assert item is not None

        self.db.add(batch)
        item.available_qty += dto.qty
        await self.db.commit()
        await self.db.refresh(batch)
        return batch

    async def get_alerts(self, shop_id: str) -> list[ShopAlert]:
        stmt = (
            select(ShopAlert)
            .where(ShopAlert.shop_id == shop_id, ShopAlert.is_read.is_(False))
            .order_by(ShopAlert.created_at.desc())
            .limit(50)
        )
        return list((await self.db.scalars(stmt)).all())
