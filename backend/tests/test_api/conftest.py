import asyncio
from collections.abc import Generator
from dataclasses import dataclass
from uuid import UUID, uuid4

import pytest
from redis.asyncio import Redis
from sqlalchemy import delete

from app.core.config import get_settings
from app.core.security import generate_api_key, hash_api_key
from app.db.session import AsyncSessionLocal
from app.models.tenant import APIKey, Tenant
from app.models.usage_log import UsageLog


@dataclass(frozen=True)
class AuthAPIKey:
    tenant_id: UUID
    key: str
    prefix: str
    plan_tier: str

    @property
    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.key}"}


@pytest.fixture
def professional_api_key() -> Generator[AuthAPIKey]:
    api_key = asyncio.run(_create_api_key("professional"))
    try:
        yield api_key
    finally:
        asyncio.run(_cleanup_api_key(api_key))


@pytest.fixture
def sandbox_api_key() -> Generator[AuthAPIKey]:
    api_key = asyncio.run(_create_api_key("sandbox"))
    try:
        yield api_key
    finally:
        asyncio.run(_cleanup_api_key(api_key))


async def _create_api_key(plan_tier: str) -> AuthAPIKey:
    plaintext_key = generate_api_key(plan_tier)
    tenant = Tenant(
        name=f"Test {plan_tier} Tenant",
        email=f"test-{uuid4()}@example.local",
        plan_tier=plan_tier,
    )
    key = APIKey(
        tenant=tenant,
        key_hash=hash_api_key(plaintext_key),
        key_prefix=plaintext_key[:10],
        plan_tier=plan_tier,
    )

    async with AsyncSessionLocal() as session:
        session.add(tenant)
        session.add(key)
        await session.commit()
        tenant_id = tenant.id
        prefix = key.key_prefix

    api_key = AuthAPIKey(
        tenant_id=tenant_id,
        key=plaintext_key,
        prefix=prefix,
        plan_tier=plan_tier,
    )
    await _cleanup_redis_for_key(api_key)
    return api_key


async def _cleanup_api_key(api_key: AuthAPIKey) -> None:
    await _cleanup_redis_for_key(api_key)
    async with AsyncSessionLocal() as session:
        await session.execute(delete(UsageLog).where(UsageLog.tenant_id == api_key.tenant_id))
        await session.execute(delete(APIKey).where(APIKey.tenant_id == api_key.tenant_id))
        await session.execute(delete(Tenant).where(Tenant.id == api_key.tenant_id))
        await session.commit()


async def _cleanup_redis_for_key(api_key: AuthAPIKey) -> None:
    redis = Redis.from_url(get_settings().redis_url, decode_responses=True)
    try:
        keys: list[str] = [f"api_key:{hash_api_key(api_key.key)}"]
        async for key in redis.scan_iter(match=f"rate:{api_key.prefix}:*"):
            keys.append(key)
        async for key in redis.scan_iter(match=f"quota:{api_key.tenant_id}:*"):
            keys.append(key)
        if keys:
            await redis.delete(*keys)
    finally:
        await redis.aclose()
