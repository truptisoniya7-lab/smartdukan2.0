from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def normalize_async_database_url(url: str) -> str:
    """Convert Prisma-style postgresql:// URLs to SQLAlchemy asyncpg URLs.

    Also strips Prisma's ``?schema=...`` query parameter because asyncpg rejects it.
    """
    if url.startswith("postgres://"):
        url = "postgresql+asyncpg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+asyncpg://" + url[len("postgresql://") :]

    parts = urlsplit(url)
    query_items = [(k, v) for k, v in parse_qsl(parts.query) if k.lower() != "schema"]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query_items), parts.fragment))


def _env_files() -> tuple[str, ...]:
    repo_root = Path(__file__).resolve().parents[3]
    backend_dir = Path(__file__).resolve().parents[2]
    return (str(repo_root / ".env"), str(backend_dir / ".env"))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_env_files(),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    NODE_ENV: Literal["development", "production", "test"] = "development"
    PORT: int = 4000

    DATABASE_URL: str = Field(
        default="postgresql://smartdukan:smartdukan_dev@localhost:5432/smartdukan?schema=public"
    )
    REDIS_URL: str = "redis://localhost:6379"

    JWT_PRIVATE_KEY_PATH: str = "./keys/private.pem"
    JWT_PUBLIC_KEY_PATH: str = "./keys/public.pem"
    JWT_ACCESS_EXPIRY: str = "15m"
    JWT_REFRESH_EXPIRY: str = "30d"

    CORS_ORIGIN: str = "http://localhost:5173"

    S3_ENDPOINT: str | None = None
    S3_ACCESS_KEY: str | None = None
    S3_SECRET_KEY: str | None = None
    S3_BUCKET: str = "smartdukan-media"
    S3_REGION: str = "ap-south-1"

    RAZORPAY_KEY_ID: str | None = None
    RAZORPAY_KEY_SECRET: str | None = None
    RAZORPAY_WEBHOOK_SECRET: str | None = None

    MSG91_AUTH_KEY: str | None = None
    MSG91_TEMPLATE_ID: str | None = None

    @property
    def async_database_url(self) -> str:
        return normalize_async_database_url(self.DATABASE_URL)

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGIN.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.NODE_ENV == "production"

    @property
    def access_expiry_seconds(self) -> int:
        return parse_duration_seconds(self.JWT_ACCESS_EXPIRY)

    @property
    def refresh_expiry_seconds(self) -> int:
        return parse_duration_seconds(self.JWT_REFRESH_EXPIRY)


def parse_duration_seconds(value: str) -> int:
    raw = value.strip().lower()
    if raw.isdigit():
        return int(raw)
    units = {"s": 1, "m": 60, "h": 3600, "d": 86400}
    suffix = raw[-1]
    if suffix in units and raw[:-1].isdigit():
        return int(raw[:-1]) * units[suffix]
    raise ValueError(f"Invalid duration format: {value!r}")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
