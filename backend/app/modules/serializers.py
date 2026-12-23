from datetime import datetime
from decimal import Decimal
from typing import Any

from app.models import (
    Category,
    InventoryItem,
    Product,
    Shop,
    ShopAlert,
    ShopCategory,
    StockBatch,
)


def _dt(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


def _num(value: Decimal | float | int | None) -> float | None:
    return float(value) if value is not None else None


def serialize_category(cat: Category) -> dict[str, Any]:
    return {
        "id": cat.id,
        "name": cat.name,
        "slug": cat.slug,
        "iconUrl": cat.icon_url,
        "parentId": cat.parent_id,
        "isActive": cat.is_active,
    }


def serialize_shop_category(sc: ShopCategory) -> dict[str, Any]:
    return {
        "shopId": sc.shop_id,
        "categoryId": sc.category_id,
        "category": serialize_category(sc.category),
    }


def serialize_alert(alert: ShopAlert) -> dict[str, Any]:
    return {
        "id": alert.id,
        "shopId": alert.shop_id,
        "type": alert.type.value if hasattr(alert.type, "value") else str(alert.type),
        "productId": alert.product_id,
        "message": alert.message,
        "meta": alert.meta,
        "isRead": alert.is_read,
        "createdAt": _dt(alert.created_at),
    }


def serialize_batch(batch: StockBatch) -> dict[str, Any]:
    return {
        "id": batch.id,
        "inventoryId": batch.inventory_id,
        "qty": batch.qty,
        "costPrice": _num(batch.cost_price),
        "expiryDate": _dt(batch.expiry_date),
        "receivedAt": _dt(batch.received_at),
    }


def serialize_inventory(
    item: InventoryItem,
    *,
    include_batches: bool = False,
    include_product: bool = False,
    summary_only: bool = False,
) -> dict[str, Any]:
    if summary_only:
        return {
            "availableQty": item.available_qty,
            "reorderPoint": item.reorder_point,
        }
    data: dict[str, Any] = {
        "id": item.id,
        "productId": item.product_id,
        "shopId": item.shop_id,
        "availableQty": item.available_qty,
        "reservedQty": item.reserved_qty,
        "reorderPoint": item.reorder_point,
        "safetyStock": item.safety_stock,
        "updatedAt": _dt(item.updated_at),
    }
    if include_batches:
        data["batches"] = [serialize_batch(b) for b in item.batches]
    if include_product:
        data["product"] = serialize_product(item.product, include_inventory=False)
    return data


def serialize_product(
    product: Product,
    *,
    include_category: bool = True,
    include_inventory: bool = True,
    inventory_summary_only: bool = False,
    include_batches: bool = False,
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": product.id,
        "shopId": product.shop_id,
        "categoryId": product.category_id,
        "sku": product.sku,
        "name": product.name,
        "description": product.description,
        "mrp": _num(product.mrp),
        "sellPrice": _num(product.sell_price),
        "unit": product.unit,
        "hsn": product.hsn,
        "imageUrl": product.image_url,
        "isActive": product.is_active,
        "createdAt": _dt(product.created_at),
        "updatedAt": _dt(product.updated_at),
    }
    if include_category and product.category is not None:
        data["category"] = serialize_category(product.category)
    if include_inventory:
        data["inventory"] = (
            serialize_inventory(
                product.inventory,
                include_batches=include_batches,
                summary_only=inventory_summary_only,
            )
            if product.inventory is not None
            else None
        )
    return data


def serialize_shop(
    shop: Shop,
    *,
    include_categories: bool = True,
    include_owner: bool = False,
    include_alerts: bool = False,
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": shop.id,
        "ownerId": shop.owner_id,
        "name": shop.name,
        "description": shop.description,
        "address": shop.address,
        "city": shop.city,
        "pincode": shop.pincode,
        "latitude": shop.latitude,
        "longitude": shop.longitude,
        "deliveryRadiusKm": shop.delivery_radius_km,
        "phone": shop.phone,
        "openingTime": shop.opening_time,
        "closingTime": shop.closing_time,
        "isOpen": shop.is_open,
        "isActive": shop.is_active,
        "logoUrl": shop.logo_url,
        "bannerUrl": shop.banner_url,
        "rating": shop.rating,
        "totalOrders": shop.total_orders,
        "createdAt": _dt(shop.created_at),
        "updatedAt": _dt(shop.updated_at),
    }
    if include_categories:
        data["categories"] = [serialize_shop_category(sc) for sc in shop.categories]
    if include_owner and shop.owner is not None:
        data["owner"] = {
            "id": shop.owner.id,
            "name": shop.owner.name,
            "phone": shop.owner.phone,
        }
    if include_alerts:
        alerts = sorted(shop.alerts, key=lambda a: a.created_at, reverse=True)[:5]
        data["alerts"] = [serialize_alert(a) for a in alerts]
    return data
