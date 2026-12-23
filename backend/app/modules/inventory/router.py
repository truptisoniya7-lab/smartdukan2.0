from typing import Annotated, Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.dependencies.auth import TokenUser, require_shopkeeper
from app.modules.inventory.service import InventoryService
from app.schemas.inventory import AddStockBatchRequest, UpdateInventoryRequest

router = APIRouter(
    prefix="/shop/inventory",
    tags=["inventory"],
    dependencies=[Depends(require_shopkeeper)],
)


@router.get("")
@router.get("/")
async def list_inventory(
    user: Annotated[TokenUser, Depends(require_shopkeeper)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[dict[str, Any]]:
    return await InventoryService(db).list_inventory(user.sub)


@router.patch("/{product_id}")
async def update_inventory(
    product_id: str,
    dto: UpdateInventoryRequest,
    user: Annotated[TokenUser, Depends(require_shopkeeper)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    return await InventoryService(db).update_inventory(user.sub, product_id, dto)


@router.post("/batches", status_code=201)
async def add_stock_batch(
    dto: AddStockBatchRequest,
    user: Annotated[TokenUser, Depends(require_shopkeeper)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    return await InventoryService(db).add_stock_batch(user.sub, dto)


@router.get("/alerts")
async def get_alerts(
    user: Annotated[TokenUser, Depends(require_shopkeeper)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[dict[str, Any]]:
    return await InventoryService(db).get_alerts(user.sub)
