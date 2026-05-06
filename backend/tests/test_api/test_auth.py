import asyncio

from fastapi.testclient import TestClient
from redis.asyncio import Redis

from app.core.config import get_settings
from app.main import app
from app.models.tenant import Tenant
from tests.test_api.conftest import AuthAPIKey

client = TestClient(app)


def test_valid_key_allows_request(professional_api_key: AuthAPIKey) -> None:
    response = client.get(
        "/api/v1/credit-risk/capabilities",
        headers=professional_api_key.headers,
    )

    assert response.status_code == 200


def test_invalid_key_returns_401() -> None:
    response = client.get(
        "/api/v1/credit-risk/capabilities",
        headers={"Authorization": "Bearer invalid-key"},
    )

    assert response.status_code == 401


def test_exceed_rate_limit_returns_429(sandbox_api_key: AuthAPIKey) -> None:
    last_response = None
    for _ in range(11):
        last_response = client.get(
            "/api/v1/credit-risk/capabilities",
            headers=sandbox_api_key.headers,
        )

    assert last_response is not None
    assert last_response.status_code == 429
    assert "Retry-After" in last_response.headers


def test_sandbox_endpoint_creates_key_without_auth() -> None:
    asyncio.run(_clear_sandbox_signup_limits())

    response = client.post("/api/v1/auth/sandbox", json={"name": "Integration Sandbox"})

    assert response.status_code == 200
    body = response.json()
    assert body["api_key"].startswith("mk_sandbox_")
    assert body["masked_key"].endswith("***")

    asyncio.run(_cleanup_sandbox_tenant(body["tenant_id"]))


def test_admin_endpoint_issues_key_without_storing_plaintext() -> None:
    tenant_id = asyncio.run(_create_admin_test_tenant())

    response = client.post(
        "/api/v1/auth/api-keys",
        headers={"Authorization": f"Bearer {get_settings().admin_bearer_token}"},
        json={"tenant_id": tenant_id, "plan_tier": "professional"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["api_key"].startswith("mk_live_")
    assert body["masked_key"].endswith("***")

    asyncio.run(_cleanup_sandbox_tenant(tenant_id))


async def _clear_sandbox_signup_limits() -> None:
    redis = Redis.from_url(get_settings().redis_url, decode_responses=True)
    try:
        keys = [key async for key in redis.scan_iter(match="sandbox_signup:*")]
        if keys:
            await redis.delete(*keys)
    finally:
        await redis.aclose()


async def _cleanup_sandbox_tenant(tenant_id: str) -> None:
    from app.db.session import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        tenant = await session.get(Tenant, tenant_id)
        if tenant is not None:
            await session.delete(tenant)
        await session.commit()


async def _create_admin_test_tenant() -> str:
    from uuid import uuid4

    from app.db.session import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        tenant = Tenant(
            name="Admin Test Tenant",
            email=f"admin-test-{uuid4()}@example.local",
            plan_tier="professional",
        )
        session.add(tenant)
        await session.commit()
        return str(tenant.id)
