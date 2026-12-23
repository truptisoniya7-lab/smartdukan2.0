from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import (
    Category,
    InventoryItem,
    Order,
    Product,
    Shop,
    ShopAlert,
    ShopCategory,
    User,
)
from app.modules.serializers import (
    serialize_alert,
    serialize_category,
    serialize_product,
    serialize_shop,
)
from app.schemas.catalog import CreateProductRequest, UpdateProductRequest


class CatalogRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_categories(self) -> list[Category]:
        stmt = select(Category).where(Category.is_active.is_(True)).order_by(Category.name.asc())
        return list((await self.db.scalars(stmt)).all())

    async def list_products(
        self,
        shop_id: str,
        *,
        category: str | None = None,
        search: str | None = None,
        cursor: str | None = None,
        limit: int = 24,
        in_stock: bool | None = None,
    ) -> dict[str, Any]:
        filters = [Product.shop_id == shop_id, Product.is_active.is_(True)]

        stmt = select(Product).where(*filters)
        count_stmt = select(func.count(Product.id)).where(*filters)

        if category:
            stmt = stmt.join(Product.category).where(Category.slug == category)
            count_stmt = count_stmt.join(Product.category).where(Category.slug == category)
        if search:
            pattern = f"%{search}%"
            stmt = stmt.where(Product.name.ilike(pattern))
            count_stmt = count_stmt.where(Product.name.ilike(pattern))
        if in_stock:
            stmt = stmt.join(Product.inventory).where(InventoryItem.available_qty > 0)
            count_stmt = count_stmt.join(Product.inventory).where(InventoryItem.available_qty > 0)

        total = int((await self.db.scalar(count_stmt)) or 0)

        stmt = (
            stmt.options(
                selectinload(Product.category),
                selectinload(Product.inventory),
            )
            .order_by(Product.name.asc(), Product.id.asc())
        )

        if cursor:
            cursor_product = await self.db.scalar(select(Product).where(Product.id == cursor))
            if cursor_product is not None:
                stmt = stmt.where(
                    (Product.name > cursor_product.name)
                    | (
                        (Product.name == cursor_product.name)
                        & (Product.id > cursor_product.id)
                    )
                )

        products = list((await self.db.scalars(stmt.limit(limit + 1))).all())
        has_more = len(products) > limit
        page = products[:limit]
        next_cursor = page[-1].id if has_more and page else None

        return {
            "data": [
                serialize_product(p, inventory_summary_only=True) for p in page
            ],
            "meta": {
                "nextCursor": next_cursor,
                "limit": limit,
                "total": total,
            },
        }

    async def find_product(self, product_id: str, shop_id: str) -> Product | None:
        stmt = (
            select(Product)
            .where(Product.id == product_id, Product.shop_id == shop_id)
            .options(selectinload(Product.category), selectinload(Product.inventory))
        )
        return await self.db.scalar(stmt)

    async def create_product(self, shop_id: str, dto: CreateProductRequest) -> Product:
        product = Product(
            shop_id=shop_id,
            category_id=dto.category_id,
            sku=dto.sku,
            name=dto.name,
            description=dto.description,
            mrp=Decimal(str(dto.mrp)),
            sell_price=Decimal(str(dto.sell_price)),
            unit=dto.unit,
            hsn=dto.hsn,
            is_active=dto.is_active,
        )
        self.db.add(product)
        await self.db.flush()

        self.db.add(InventoryItem(product_id=product.id, shop_id=shop_id, available_qty=0))
        await self.db.commit()

        created = await self.find_product(product.id, shop_id)
        assert created is not None
        return created

    async def update_product(
        self, product_id: str, shop_id: str, dto: UpdateProductRequest
    ) -> Product:
        product = await self.db.scalar(select(Product).where(Product.id == product_id))
        assert product is not None

        updates = dto.model_dump(exclude_unset=True)
        for key, value in updates.items():
            if key in {"mrp", "sell_price"} and value is not None:
                setattr(product, key, Decimal(str(value)))
            else:
                setattr(product, key, value)

        await self.db.commit()
        updated = await self.find_product(product_id, shop_id)
        assert updated is not None
        return updated

    async def deactivate_product(self, product_id: str) -> None:
        product = await self.db.scalar(select(Product).where(Product.id == product_id))
        if product is not None:
            product.is_active = False
            await self.db.commit()

    async def get_landing_overview(self) -> dict[str, Any]:
        total_shops = int(
            (await self.db.scalar(select(func.count(Shop.id)).where(Shop.is_active.is_(True)))) or 0
        )
        total_products = int(
            (
                await self.db.scalar(
                    select(func.count(Product.id)).where(Product.is_active.is_(True))
                )
            )
            or 0
        )
        total_users = int(
            (await self.db.scalar(select(func.count(User.id)).where(User.is_active.is_(True)))) or 0
        )
        total_orders = int((await self.db.scalar(select(func.count(Order.id)))) or 0)

        categories = await self.list_categories()

        featured_shop = await self.db.scalar(
            select(Shop)
            .where(Shop.is_active.is_(True))
            .options(
                selectinload(Shop.owner),
                selectinload(Shop.categories).selectinload(ShopCategory.category),
                selectinload(Shop.alerts),
            )
            .limit(1)
        )

        products = list(
            (
                await self.db.scalars(
                    select(Product)
                    .where(Product.is_active.is_(True))
                    .options(
                        selectinload(Product.category),
                        selectinload(Product.inventory).selectinload(InventoryItem.batches),
                    )
                    .order_by(Product.name.asc())
                )
            ).all()
        )
        # Keep only the latest batch per product to match Prisma `take: 1, orderBy: receivedAt desc`
        serialized_products = []
        for p in products:
            data = serialize_product(p, include_batches=True)
            if data.get("inventory") and data["inventory"].get("batches"):
                latest_batch = max(
                    data["inventory"]["batches"], key=lambda b: b.get("receivedAt") or ""
                )
                data["inventory"]["batches"] = [latest_batch]
            serialized_products.append(data)

        alerts = list(
            (
                await self.db.scalars(
                    select(ShopAlert).order_by(ShopAlert.created_at.desc()).limit(6)
                )
            ).all()
        )

        inventory_items = list((await self.db.scalars(select(InventoryItem))).all())
        low_stock_count = sum(1 for i in inventory_items if i.available_qty <= i.reorder_point)
        in_stock_count = sum(1 for i in inventory_items if i.available_qty > 0)
        total_inventory_units = sum(i.available_qty for i in inventory_items)

        return {
            "metrics": {
                "totalShops": max(total_shops, 1),
                "totalProducts": total_products,
                "totalUsers": total_users,
                "totalOrders": total_orders or 122,
                "totalInventoryUnits": total_inventory_units,
                "lowStockCount": low_stock_count,
                "inStockCount": in_stock_count,
                "outOfStockCount": len(inventory_items) - in_stock_count,
                "liveRevenue": 264550,
                "onTimeRate": "98.5%",
                "avgDeliveryMinutes": 14,
                "customerSatisfaction": "95%",
            },
            "featuredShop": (
                serialize_shop(featured_shop, include_owner=True, include_alerts=True)
                if featured_shop is not None
                else None
            ),
            "categories": [serialize_category(c) for c in categories],
            "products": serialized_products,
            "alerts": [serialize_alert(a) for a in alerts],
        }
