from datetime import timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import utc_now_naive
from app.models import (
    Category,
    InventoryItem,
    Product,
    Shop,
    ShopCategory,
    StockBatch,
    User,
)
from app.schemas.shop import CreateShopRequest, UpdateShopRequest

DEFAULT_PRODUCTS = [
    {
        "sku": "ATTA-5KG",
        "name": "Aashirvaad Atta 5kg",
        "mrp": Decimal("265.00"),
        "sell_price": Decimal("249.00"),
        "unit": "5kg",
        "slug": "grocery",
        "qty": 24,
        "cost_price": Decimal("220.00"),
    },
    {
        "sku": "MILK-1L",
        "name": "Amul Full Cream Milk 1L",
        "mrp": Decimal("68.00"),
        "sell_price": Decimal("68.00"),
        "unit": "1L",
        "slug": "dairy",
        "qty": 40,
        "cost_price": Decimal("58.00"),
    },
    {
        "sku": "COKE-600ML",
        "name": "Coca-Cola 600ml",
        "mrp": Decimal("40.00"),
        "sell_price": Decimal("38.00"),
        "unit": "600ml",
        "slug": "beverages",
        "qty": 48,
        "cost_price": Decimal("30.00"),
    },
    {
        "sku": "LAYS-MASALA",
        "name": "Lay's Masala 26g",
        "mrp": Decimal("20.00"),
        "sell_price": Decimal("20.00"),
        "unit": "26g",
        "slug": "snacks",
        "qty": 60,
        "cost_price": Decimal("14.00"),
    },
    {
        "sku": "TOOR-DAL-1",
        "name": "Toor Dal 1kg",
        "mrp": Decimal("135.00"),
        "sell_price": Decimal("128.00"),
        "unit": "1kg",
        "slug": "grocery",
        "qty": 18,
        "cost_price": Decimal("110.00"),
    },
    {
        "sku": "MILK-500ML",
        "name": "Amul Toned Milk 500ml",
        "mrp": Decimal("34.00"),
        "sell_price": Decimal("34.00"),
        "unit": "500ml",
        "slug": "dairy",
        "qty": 5,
        "cost_price": Decimal("28.00"),
    },
    {
        "sku": "OIL-SUNF-1L",
        "name": "Sunflower Oil 1L",
        "mrp": Decimal("145.00"),
        "sell_price": Decimal("138.00"),
        "unit": "1L",
        "slug": "grocery",
        "qty": 0,
        "cost_price": Decimal("120.00"),
    },
]


class ShopRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    def _with_categories(self, stmt: Any) -> Any:
        return stmt.options(selectinload(Shop.categories).selectinload(ShopCategory.category))

    async def find_by_id(self, shop_id: str) -> Shop | None:
        stmt = self._with_categories(select(Shop).where(Shop.id == shop_id))
        return await self.db.scalar(stmt)

    async def find_by_owner_id(self, owner_id: str, *, include_categories: bool = False) -> Shop | None:
        stmt = select(Shop).where(Shop.owner_id == owner_id)
        if include_categories:
            stmt = self._with_categories(stmt)
        return await self.db.scalar(stmt)

    async def ensure_shop_for_user(self, owner_id: str) -> Shop:
        existing = await self.find_by_owner_id(owner_id, include_categories=True)
        if existing is not None:
            return existing

        user = await self.db.scalar(select(User).where(User.id == owner_id))
        user_name = user.name if user else "My"
        all_categories = list((await self.db.scalars(select(Category))).all())

        shop = Shop(
            owner_id=owner_id,
            name=f"{user_name}'s Dukan",
            description=f"Local neighbourhood store operated by {user_name}.",
            address="12, Main Bazaar Road",
            city="Bengaluru",
            pincode="560001",
            phone=user.phone if user else "+919876543210",
            latitude=12.9716,
            longitude=77.5946,
            delivery_radius_km=5.0,
            is_open=True,
            is_active=True,
        )
        self.db.add(shop)
        await self.db.flush()

        for cat in all_categories:
            self.db.add(ShopCategory(shop_id=shop.id, category_id=cat.id))

        cat_by_slug = {c.slug: c for c in all_categories}
        fallback_cat = all_categories[0] if all_categories else None

        for item_def in DEFAULT_PRODUCTS:
            cat = cat_by_slug.get(str(item_def["slug"])) or fallback_cat
            if cat is None:
                continue
            product = Product(
                shop_id=shop.id,
                category_id=cat.id,
                sku=str(item_def["sku"]),
                name=str(item_def["name"]),
                mrp=item_def["mrp"],
                sell_price=item_def["sell_price"],
                unit=str(item_def["unit"]),
            )
            self.db.add(product)
            await self.db.flush()

            qty = int(item_def["qty"])
            inventory = InventoryItem(
                product_id=product.id,
                shop_id=shop.id,
                available_qty=qty,
                reorder_point=10,
                safety_stock=5,
            )
            self.db.add(inventory)
            await self.db.flush()

            if qty > 0:
                self.db.add(
                    StockBatch(
                        inventory_id=inventory.id,
                        qty=qty,
                        cost_price=item_def["cost_price"],
                        expiry_date=utc_now_naive() + timedelta(days=30),
                    )
                )

        await self.db.commit()
        refreshed = await self.find_by_id(shop.id)
        assert refreshed is not None
        return refreshed

    async def create(self, owner_id: str, dto: CreateShopRequest) -> Shop:
        data = dto.model_dump(exclude={"categories"})
        shop = Shop(owner_id=owner_id, **data)
        self.db.add(shop)
        await self.db.flush()

        for category_id in dto.categories:
            self.db.add(ShopCategory(shop_id=shop.id, category_id=category_id))

        await self.db.commit()
        created = await self.find_by_id(shop.id)
        assert created is not None
        return created

    async def update(self, shop_id: str, dto: UpdateShopRequest) -> Shop:
        shop = await self.db.scalar(select(Shop).where(Shop.id == shop_id))
        assert shop is not None

        updates = dto.model_dump(exclude_unset=True, exclude={"categories"})
        for key, value in updates.items():
            setattr(shop, key, value)

        if dto.categories is not None:
            await self.db.execute(delete(ShopCategory).where(ShopCategory.shop_id == shop_id))
            for category_id in dto.categories:
                self.db.add(ShopCategory(shop_id=shop_id, category_id=category_id))

        await self.db.commit()
        updated = await self.find_by_id(shop_id)
        assert updated is not None
        return updated

    async def find_nearby(
        self,
        *,
        lat: float,
        lng: float,
        radius_km: float,
        cursor: str | None = None,
        limit: int = 20,
    ) -> dict[str, Any]:
        # PostgreSQL Haversine distance filter matching the original Express query
        sql = text(
            """
            SELECT
                id, name, latitude, longitude, rating, "isOpen" AS is_open, "logoUrl" AS logo_url,
                (6371 * acos(
                    LEAST(1.0, GREATEST(-1.0,
                        cos(radians(:lat)) * cos(radians(latitude)) *
                        cos(radians(longitude) - radians(:lng)) +
                        sin(radians(:lat)) * sin(radians(latitude))
                    ))
                )) AS distance_km
            FROM shops
            WHERE "isActive" = true
              AND (6371 * acos(
                    LEAST(1.0, GREATEST(-1.0,
                        cos(radians(:lat)) * cos(radians(latitude)) *
                        cos(radians(longitude) - radians(:lng)) +
                        sin(radians(:lat)) * sin(radians(latitude))
                    ))
              )) <= :radius_km
            ORDER BY distance_km ASC
            LIMIT :fetch_limit
            """
        )
        rows = (
            await self.db.execute(
                sql,
                {"lat": lat, "lng": lng, "radius_km": radius_km, "fetch_limit": limit + 1},
            )
        ).mappings().all()

        has_more = len(rows) > limit
        sliced = [dict(r) for r in rows[:limit]]
        next_cursor = sliced[-1]["id"] if has_more and sliced else None
        return {"data": sliced, "nextCursor": next_cursor}
