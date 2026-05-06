from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, Field
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_middleware import get_current_month_usage
from app.core.config import get_settings
from app.core.redis import get_redis_client
from app.core.security import (
    TenantContext,
    extract_bearer_token,
    generate_api_key,
    hash_api_key,
    mask_api_key,
)
from app.db.session import get_async_session
from app.models.tenant import APIKey, Tenant

PlanTier = Literal["sandbox", "professional", "enterprise"]

router = APIRouter()
SESSION_DEPENDENCY = Depends(get_async_session)


class APIKeyIssueRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tenant_id: UUID
    plan_tier: PlanTier = "professional"


class SandboxKeyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(default="Sandbox Tenant", max_length=255)
    email: str | None = Field(default=None, max_length=320)


class APIKeyResponse(BaseModel):
    tenant_id: UUID
    api_key: str
    key_prefix: str
    masked_key: str
    plan_tier: PlanTier


class RevokeKeyResponse(BaseModel):
    key_prefix: str
    revoked: bool


class UsageResponse(BaseModel):
    tenant_id: UUID
    current_month_usage: int
    plan_tier: str


def require_admin(request: Request) -> None:
    token = extract_bearer_token(request.headers.get("Authorization"))
    if token != get_settings().admin_bearer_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin token.")


@router.post(
    "/api-keys",
    response_model=APIKeyResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
async def issue_api_key(
    payload: APIKeyIssueRequest,
    session: AsyncSession = SESSION_DEPENDENCY,
) -> APIKeyResponse:
    tenant = await session.get(Tenant, payload.tenant_id)
    if tenant is None or not tenant.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found.")

    plaintext_key = generate_api_key(payload.plan_tier)
    key = APIKey(
        tenant_id=tenant.id,
        key_hash=hash_api_key(plaintext_key),
        key_prefix=plaintext_key[:10],
        plan_tier=payload.plan_tier,
    )
    session.add(key)
    await session.commit()

    return APIKeyResponse(
        tenant_id=tenant.id,
        api_key=plaintext_key,
        key_prefix=key.key_prefix,
        masked_key=mask_api_key(plaintext_key),
        plan_tier=payload.plan_tier,
    )


@router.delete(
    "/api-keys/{prefix}",
    response_model=RevokeKeyResponse,
    dependencies=[Depends(require_admin)],
)
async def revoke_api_key(
    prefix: str,
    session: AsyncSession = SESSION_DEPENDENCY,
) -> RevokeKeyResponse:
    result = await session.execute(
        select(APIKey).where(APIKey.key_prefix == prefix, APIKey.is_active.is_(True))
    )
    api_key = result.scalars().first()
    if api_key is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="API key not found.")

    api_key.is_active = False
    await session.commit()
    return RevokeKeyResponse(key_prefix=prefix, revoked=True)


@router.get("/usage", response_model=UsageResponse)
async def current_usage(
    request: Request,
    session: AsyncSession = SESSION_DEPENDENCY,
) -> UsageResponse:
    context = _tenant_context(request)
    usage = await get_current_month_usage(session, context.tenant_id)
    return UsageResponse(
        tenant_id=context.tenant_id,
        current_month_usage=usage,
        plan_tier=context.plan_tier,
    )


@router.post("/sandbox", response_model=APIKeyResponse, status_code=status.HTTP_200_OK)
async def create_sandbox_key(
    request: Request,
    payload: SandboxKeyRequest | None = None,
    session: AsyncSession = SESSION_DEPENDENCY,
) -> APIKeyResponse:
    state_redis = getattr(request.app.state, "redis", None)
    redis = state_redis if isinstance(state_redis, Redis) else get_redis_client()
    client_host = request.client.host if request.client else "unknown"
    try:
        await _enforce_sandbox_daily_limit(redis, client_host)
    finally:
        if state_redis is None:
            await redis.aclose()

    now_token = datetime.now(UTC).strftime("%Y%m%d%H%M%S")
    tenant = Tenant(
        name=payload.name if payload else "Sandbox Tenant",
        email=(
            payload.email
            if payload and payload.email
            else f"sandbox-{hash_api_key(client_host)[:16]}-{now_token}@sandbox.local"
        ),
        plan_tier="sandbox",
    )
    plaintext_key = generate_api_key("sandbox")
    key = APIKey(
        tenant=tenant,
        key_hash=hash_api_key(plaintext_key),
        key_prefix=plaintext_key[:10],
        plan_tier="sandbox",
    )
    session.add(tenant)
    session.add(key)
    await session.commit()

    return APIKeyResponse(
        tenant_id=tenant.id,
        api_key=plaintext_key,
        key_prefix=key.key_prefix,
        masked_key=mask_api_key(plaintext_key),
        plan_tier="sandbox",
    )


async def _enforce_sandbox_daily_limit(redis: Redis, client_host: str) -> None:
    today = datetime.now(UTC).strftime("%Y%m%d")
    ip_hash = hash_api_key(client_host)
    key = f"sandbox_signup:{ip_hash}:{today}"
    count = await redis.incr(key)
    if count == 1:
        await redis.expire(key, 24 * 60 * 60)
    if count > 1:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Sandbox key daily limit exceeded.",
            headers={"Retry-After": str(24 * 60 * 60)},
        )


def _tenant_context(request: Request) -> TenantContext:
    context = getattr(request.state, "tenant_context", None)
    if context is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key.",
        )
    if not isinstance(context, TenantContext):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid tenant context.",
        )
    return context
