"""Seed Smart Dukan 2.0 database — Python equivalent of prisma/seed.ts."""

import asyncio
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
import sys

# Allow running directly as: python scripts/seed.py
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app.core.database import AsyncSessionLocal, dispose_db
from app.core.security import hash_password, utc_now_naive
from app.models import (
    AlertType,
    Category,
    InventoryItem,
    Product,
    RiderProfile,
    Role,
    Shop,
    ShopAlert,
    ShopCategory,
    StockBatch,
    User,
)


async def seed() -> None:
    print("Seeding Smart Dukan 2.0...")

    async with AsyncSessionLocal() as db:
        # ── Categories ────────────────────────────────────────
        category_defs = [
            ("Grocery", "grocery", "🛒"),
            ("Dairy", "dairy", "🥛"),
            ("Beverages", "beverages", "🥤"),
            ("Snacks", "snacks", "🍿"),
            ("Personal Care", "personal-care", "🧴"),
            ("Household", "household", "🏠"),
        ]
        categories: dict[str, Category] = {}
        for name, slug, icon in category_defs:
            cat = await db.scalar(select(Category).where(Category.slug == slug))
            if cat is None:
                cat = Category(name=name, slug=slug, icon_url=icon)
                db.add(cat)
                await db.flush()
            categories[slug] = cat
        print(f"  {len(categories)} categories ready")

        # ── Shopkeeper ────────────────────────────────────────
        shopkeeper = await db.scalar(select(User).where(User.phone == "+919876543210"))
        if shopkeeper is None:
            shopkeeper = User(
                phone="+919876543210",
                email="ramesh@smartdukan.dev",
                name="Ramesh Kumar",
                password_hash=hash_password("Shopkeeper@123"),
                role=Role.SHOPKEEPER,
                is_verified=True,
            )
            db.add(shopkeeper)
            await db.flush()

        # ── Shop ──────────────────────────────────────────────
        shop = await db.scalar(select(Shop).where(Shop.owner_id == shopkeeper.id))
        if shop is None:
            shop = Shop(
                owner_id=shopkeeper.id,
                name="Ramesh's Kirana Store",
                description="Your trusted neighbourhood grocery store since 1995.",
                address="12, MG Road, Koramangala",
                city="Bengaluru",
                pincode="560034",
                phone="+919876543210",
                latitude=12.9352,
                longitude=77.6245,
                delivery_radius_km=3.0,
                is_open=True,
            )
            db.add(shop)
            await db.flush()
            for cat in categories.values():
                db.add(ShopCategory(shop_id=shop.id, category_id=cat.id))

        # ── Products + Inventory ──────────────────────────────
        product_defs = [
            ("ATTA-5KG", "Aashirvaad Atta 5kg", "grocery", "265.00", "249.00", "5kg", 24, "220.00"),
            ("MILK-1L", "Amul Full Cream Milk 1L", "dairy", "68.00", "68.00", "1L", 40, "58.00"),
            ("COKE-600ML", "Coca-Cola 600ml", "beverages", "40.00", "38.00", "600ml", 48, "30.00"),
            ("LAYS-MASALA", "Lay's Masala 26g", "snacks", "20.00", "20.00", "26g", 60, "14.00"),
            ("TOOR-DAL-1", "Toor Dal 1kg", "grocery", "135.00", "128.00", "1kg", 18, "110.00"),
            ("MILK-500ML", "Amul Toned Milk 500ml", "dairy", "34.00", "34.00", "500ml", 5, "28.00"),
            ("OIL-SUNF-1L", "Sunflower Oil 1L", "grocery", "145.00", "138.00", "1L", 0, "120.00"),
        ]
        for sku, name, slug, mrp, sell, unit, qty, cost in product_defs:
            existing = await db.scalar(
                select(Product).where(Product.shop_id == shop.id, Product.sku == sku)
            )
            if existing is None:
                product = Product(
                    shop_id=shop.id,
                    category_id=categories[slug].id,
                    sku=sku,
                    name=name,
                    mrp=Decimal(mrp),
                    sell_price=Decimal(sell),
                    unit=unit,
                )
                db.add(product)
                await db.flush()
                inv = InventoryItem(
                    product_id=product.id,
                    shop_id=shop.id,
                    available_qty=qty,
                    reorder_point=10,
                    safety_stock=5,
                )
                db.add(inv)
                await db.flush()
                if qty > 0:
                    expiry = utc_now_naive() + timedelta(days=7) if slug == "dairy" else None
                    db.add(
                        StockBatch(
                            inventory_id=inv.id,
                            qty=qty,
                            cost_price=Decimal(cost),
                            expiry_date=expiry,
                        )
                    )
        print(f"  {len(product_defs)} products + inventory ready")

        # ── Customer ──────────────────────────────────────────
        customer = await db.scalar(select(User).where(User.phone == "+919123456789"))
        if customer is None:
            customer = User(
                phone="+919123456789",
                name="Anjali Singh",
                password_hash=hash_password("Customer@123"),
                role=Role.CUSTOMER,
                is_verified=True,
            )
            db.add(customer)

        # ── Rider ─────────────────────────────────────────────
        rider = await db.scalar(select(User).where(User.phone == "+919988776655"))
        if rider is None:
            rider = User(
                phone="+919988776655",
                name="Sohail Khan",
                password_hash=hash_password("Rider@123"),
                role=Role.RIDER,
                is_verified=True,
            )
            db.add(rider)
            await db.flush()

        rider_profile = await db.scalar(
            select(RiderProfile).where(RiderProfile.user_id == rider.id)
        )
        if rider_profile is None:
            db.add(
                RiderProfile(
                    user_id=rider.id,
                    vehicle_type="two-wheeler",
                    is_available=True,
                    city="Bengaluru",
                    locality="Koramangala",
                    is_verified=True,
                )
            )

        # ── Alerts ────────────────────────────────────────────
        milk_product = await db.scalar(
            select(Product).where(Product.shop_id == shop.id, Product.sku == "MILK-500ML")
        )
        if milk_product is not None:
            db.add(
                ShopAlert(
                    shop_id=shop.id,
                    product_id=milk_product.id,
                    type=AlertType.LOW_STOCK,
                    message="Amul Toned Milk 500ml is running low (5 units). Reorder point: 10.",
                )
            )

        oil_product = await db.scalar(
            select(Product).where(Product.shop_id == shop.id, Product.sku == "OIL-SUNF-1L")
        )
        if oil_product is not None:
            db.add(
                ShopAlert(
                    shop_id=shop.id,
                    product_id=oil_product.id,
                    type=AlertType.LOW_STOCK,
                    message="Sunflower Oil 1L is out of stock. Customers are asking for it.",
                )
            )

        await db.commit()
    await dispose_db()
    print("Seed complete!")
    print("  Shopkeeper -> phone: +919876543210  password: Shopkeeper@123")
    print("  Customer   -> phone: +919123456789  password: Customer@123")
    print("  Rider      -> phone: +919988776655  password: Rider@123")


if __name__ == "__main__":
    asyncio.run(seed())
