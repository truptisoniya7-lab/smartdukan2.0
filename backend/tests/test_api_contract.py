from httpx import AsyncClient

from app.core.security import sign_access_token


def test_all_expected_routes_registered(app) -> None:
    spec = app.openapi()
    paths_by_method: set[tuple[str, str]] = {
        (method.upper(), path)
        for path, operations in spec["paths"].items()
        for method in operations
    }

    expected = {
        ("GET", "/healthz"),
        ("GET", "/readyz"),
        ("POST", "/api/v1/auth/register"),
        ("POST", "/api/v1/auth/login"),
        ("POST", "/api/v1/auth/otp/request"),
        ("POST", "/api/v1/auth/otp/verify"),
        ("POST", "/api/v1/auth/refresh"),
        ("POST", "/api/v1/auth/logout"),
        ("GET", "/api/v1/shops"),
        ("GET", "/api/v1/shops/me/shop"),
        ("GET", "/api/v1/shops/{shop_id}"),
        ("POST", "/api/v1/shops"),
        ("PATCH", "/api/v1/shops/me"),
        ("GET", "/api/v1/landing-overview"),
        ("GET", "/api/v1/categories"),
        ("GET", "/api/v1/shops/{shop_id}/products"),
        ("POST", "/api/v1/shop/products"),
        ("PATCH", "/api/v1/shop/products/{product_id}"),
        ("DELETE", "/api/v1/shop/products/{product_id}"),
        ("GET", "/api/v1/shop/inventory"),
        ("PATCH", "/api/v1/shop/inventory/{product_id}"),
        ("POST", "/api/v1/shop/inventory/batches"),
        ("GET", "/api/v1/shop/inventory/alerts"),
    }
    missing = expected - paths_by_method
    assert not missing, f"Missing routes: {sorted(missing)}"


async def test_refresh_missing_cookie_contract(client: AsyncClient) -> None:
    res = await client.post("/api/v1/auth/refresh")
    assert res.status_code == 401
    assert res.json() == {"code": "TOKEN_MISSING", "detail": "No refresh token cookie."}


async def test_protected_endpoint_requires_auth(client: AsyncClient) -> None:
    res = await client.get("/api/v1/shop/inventory")
    assert res.status_code == 401
    assert res.json()["code"] == "UNAUTHORIZED"


async def test_shopkeeper_rbac_blocks_customer(client: AsyncClient) -> None:
    token = sign_access_token(user_id="cust-1", role="CUSTOMER", name="Anjali")
    res = await client.get(
        "/api/v1/shop/inventory",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 403
    assert res.json()["code"] == "FORBIDDEN"


async def test_validation_error_rfc7807(client: AsyncClient) -> None:
    res = await client.post("/api/v1/auth/login", json={})
    assert res.status_code == 422
    body = res.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert "errors" in body
