import pytest
from pydantic import ValidationError

from app.core.config import normalize_async_database_url, parse_duration_seconds
from app.core.security import (
    decode_access_token,
    generate_opaque_token,
    hash_otp,
    hash_password,
    hash_token,
    sign_access_token,
    verify_otp_hash,
    verify_password,
)
from app.schemas.auth import RegisterRequest
from app.schemas.catalog import CreateProductRequest


def test_normalize_async_database_url() -> None:
    raw = "postgresql://smartdukan:pass@localhost:5432/smartdukan?schema=public&sslmode=disable"
    normalized = normalize_async_database_url(raw)
    assert normalized.startswith("postgresql+asyncpg://")
    assert "schema=" not in normalized
    assert "sslmode=disable" in normalized


def test_parse_duration_seconds() -> None:
    assert parse_duration_seconds("15m") == 900
    assert parse_duration_seconds("30d") == 30 * 86400
    assert parse_duration_seconds("2h") == 7200
    assert parse_duration_seconds("60") == 60


def test_password_and_otp_hashing() -> None:
    pw_hash = hash_password("Shopkeeper@123")
    assert pw_hash.startswith("$argon2id$")
    assert verify_password(pw_hash, "Shopkeeper@123") is True
    assert verify_password(pw_hash, "wrong") is False

    otp_hash = hash_otp("482910")
    assert verify_otp_hash("482910", otp_hash) is True
    assert verify_otp_hash("000000", otp_hash) is False


def test_rs256_jwt_roundtrip() -> None:
    token = sign_access_token(user_id="user-1", role="SHOPKEEPER", name="Ramesh")
    payload = decode_access_token(token)
    assert payload["sub"] == "user-1"
    assert payload["role"] == "SHOPKEEPER"
    assert payload["name"] == "Ramesh"
    assert payload["exp"] > payload["iat"]


def test_opaque_token_hash() -> None:
    raw = generate_opaque_token()
    assert len(raw) == 64
    assert len(hash_token(raw)) == 64


def test_register_schema_validation() -> None:
    req = RegisterRequest(
        name="Ramesh Kumar",
        phone="+919876543210",
        email="ramesh@smartdukan.dev",
        password="Password1",
        role="SHOPKEEPER",
    )
    assert req.phone == "+919876543210"

    with pytest.raises(ValidationError):
        RegisterRequest(name="R", phone="12345", password="weak")


def test_product_camel_case_alias() -> None:
    req = CreateProductRequest.model_validate(
        {
            "sku": "ATTA-5KG",
            "name": "Aashirvaad Atta 5kg",
            "categoryId": "cat-1",
            "mrp": 265.0,
            "sellPrice": 249.0,
            "unit": "5kg",
        }
    )
    assert req.category_id == "cat-1"
    assert req.sell_price == 249.0
