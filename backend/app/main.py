from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.database import check_db_connection, dispose_db
from app.core.errors import register_error_handlers
from app.core.middleware import RequestContextMiddleware
from app.core.redis import close_redis, get_redis
from app.modules.auth.router import router as auth_router
from app.modules.catalog.router import router as catalog_router
from app.modules.inventory.router import router as inventory_router
from app.modules.shop.router import router as shop_router

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    logger.info("starting_smart_dukan_api", env=settings.NODE_ENV, port=settings.PORT)
    get_redis()
    yield
    await close_redis()
    await dispose_db()
    logger.info("shutdown_complete")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Smart Dukan 2.0 API",
        version="2.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "Idempotency-Key", "X-Request-Id"],
    )

    register_error_handlers(app)

    @app.get("/healthz", tags=["system"])
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz", tags=["system"])
    async def readyz() -> JSONResponse:
        try:
            await check_db_connection()
            await get_redis().ping()
            return JSONResponse(
                status_code=200,
                content={"status": "ok", "db": "ok", "redis": "ok"},
            )
        except Exception as exc:
            return JSONResponse(
                status_code=503,
                content={"status": "error", "detail": str(exc)},
            )

    api_v1 = APIRouter(prefix="/api/v1")
    api_v1.include_router(auth_router)
    api_v1.include_router(shop_router)
    api_v1.include_router(catalog_router)
    api_v1.include_router(inventory_router)
    app.include_router(api_v1)

    return app


app = create_app()
