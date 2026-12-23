from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.dependencies.auth import TokenUser, require_shopkeeper
from app.modules.catalog.service import CatalogService
from app.schemas.catalog import CreateProductRequest, UpdateProductRequest

router = APIRouter(tags=["catalog"])


@router.get("/landing-overview")
async def get_landing_overview(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    return await CatalogService(db).get_landing_overview()


@router.get("/categories")
async def get_categories(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[dict[str, Any]]:
    return await CatalogService(db).get_categories()


@router.get("/shops/{shop_id}/products")
async def list_products(
    shop_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    category: str | None = None,
    search: str | None = None,
    cursor: str | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 24,
    in_stock: Annotated[bool | None, Query(alias="inStock")] = None,
) -> dict[str, Any]:
    return await CatalogService(db).list_products(
        shop_id,
        category=category,
        search=search,
        cursor=cursor,
        limit=limit,
        in_stock=in_stock,
    )


@router.post("/shop/products", status_code=201)
async def create_product(
    dto: CreateProductRequest,
    user: Annotated[TokenUser, Depends(require_shopkeeper)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    return await CatalogService(db).create_product(user.sub, dto)


@router.patch("/shop/products/{product_id}")
async def update_product(
    product_id: str,
    dto: UpdateProductRequest,
    user: Annotated[TokenUser, Depends(require_shopkeeper)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    return await CatalogService(db).update_product(user.sub, product_id, dto)


@router.delete("/shop/products/{product_id}", status_code=204)
async def delete_product(
    product_id: str,
    user: Annotated[TokenUser, Depends(require_shopkeeper)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Response:
    await CatalogService(db).delete_product(user.sub, product_id)
    return Response(status_code=204)
