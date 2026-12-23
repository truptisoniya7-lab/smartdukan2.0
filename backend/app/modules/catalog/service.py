from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ApiError
from app.modules.catalog.repository import CatalogRepository
from app.modules.serializers import serialize_category, serialize_product
from app.modules.shop.repository import ShopRepository
from app.schemas.catalog import CreateProductRequest, UpdateProductRequest


class CatalogService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = CatalogRepository(db)
        self.shop_repo = ShopRepository(db)

    async def get_categories(self) -> list[dict[str, Any]]:
        categories = await self.repo.list_categories()
        return [serialize_category(c) for c in categories]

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
        return await self.repo.list_products(
            shop_id,
            category=category,
            search=search,
            cursor=cursor,
            limit=limit,
            in_stock=in_stock,
        )

    async def get_product(self, product_id: str, shop_id: str) -> Any:
        product = await self.repo.find_product(product_id, shop_id)
        if product is None:
            raise ApiError(
                status=404,
                code="PRODUCT_NOT_FOUND",
                title="Not Found",
                detail="Product not found.",
            )
        return product

    async def create_product(self, owner_id: str, dto: CreateProductRequest) -> dict[str, Any]:
        shop = await self.shop_repo.ensure_shop_for_user(owner_id)
        product = await self.repo.create_product(shop.id, dto)
        return serialize_product(product)

    async def update_product(
        self, owner_id: str, product_id: str, dto: UpdateProductRequest
    ) -> dict[str, Any]:
        shop = await self.shop_repo.ensure_shop_for_user(owner_id)
        await self.get_product(product_id, shop.id)
        updated = await self.repo.update_product(product_id, shop.id, dto)
        return serialize_product(updated)

    async def delete_product(self, owner_id: str, product_id: str) -> None:
        shop = await self.shop_repo.ensure_shop_for_user(owner_id)
        await self.get_product(product_id, shop.id)
        await self.repo.deactivate_product(product_id)

    async def get_landing_overview(self) -> dict[str, Any]:
        return await self.repo.get_landing_overview()
