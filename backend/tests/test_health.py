from httpx import AsyncClient


async def test_healthz(client: AsyncClient) -> None:
    res = await client.get("/healthz")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}
    assert "x-request-id" in res.headers
    assert res.headers.get("x-content-type-options") == "nosniff"


async def test_not_found_rfc7807(client: AsyncClient) -> None:
    res = await client.get("/api/v1/does-not-exist")
    assert res.status_code == 404
    body = res.json()
    assert body["code"] == "NOT_FOUND"
    assert body["status"] == 404
    assert body["type"] == "https://smartdukan.app/errors/not_found"
    assert body["instance"] == "/api/v1/does-not-exist"
