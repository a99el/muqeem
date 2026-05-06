import json
import time
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import cast
from uuid import UUID, uuid4

from fastapi import HTTPException
from redis.asyncio import Redis
from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.audit_logger import log_request
from app.core.rate_limiter import enforce_rate_limit
from app.core.redis import get_redis_client
from app.core.security import TenantContext, extract_bearer_token, hash_api_key, mask_api_key
from app.db.session import AsyncSessionLocal
from app.models.tenant import APIKey, Tenant
from app.models.usage_log import UsageLog

MONTHLY_QUOTAS = {
    "sandbox": 500,
    "professional": 5_000,
    "enterprise": None,
}

PUBLIC_PATH_SUFFIXES = (
    "/health",
    "/auth/api-keys",
    "/auth/sandbox",
    "/openapi.json",
    "/docs",
    "/redoc",
)


class AuthRateLimitAuditMiddleware(BaseHTTPMiddleware):
    """Authenticate API calls, enforce quotas, and log metadata only."""

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        if _is_public_path(request.url.path):
            public_response = await call_next(request)
            return public_response

        request_id = _request_id_from_header(request.headers.get("X-Request-ID"))
        request.state.request_id = request_id
        start = time.perf_counter()
        context: TenantContext | None = None
        module = _module_from_path(request.url.path)
        session = AsyncSessionLocal()
        state_redis = getattr(request.app.state, "redis", None)
        redis = cast(Redis, state_redis) if state_redis is not None else get_redis_client()

        try:
            token = extract_bearer_token(request.headers.get("Authorization"))
            context = await validate_api_key(token, session, redis)
            request.state.tenant_context = context

            await enforce_rate_limit(redis, context.api_key_prefix, context.plan_tier)
            await enforce_monthly_quota(redis, context.tenant_id, context.plan_tier)

            downstream_response = await call_next(request)
            response = downstream_response
            return downstream_response
        except HTTPException as exc:
            detail = exc.detail
            if isinstance(detail, dict) and "error" in detail:
                content = detail
            else:
                content = {
                    "error": {
                        "code": "UNAUTHORIZED" if exc.status_code == 401 else "HTTP_ERROR",
                        "message": str(detail),
                        "field": None,
                        "request_id": str(request_id),
                        "docs": "https://docs.muqeem.sa/errors/HTTP_ERROR",
                    }
                }
            response = JSONResponse(
                status_code=exc.status_code,
                content=content,
                headers=exc.headers,
            )
            return response
        finally:
            if context is not None:
                latency_ms = int((time.perf_counter() - start) * 1000)
                local_response = locals().get("response")
                status_code = local_response.status_code if local_response is not None else 500
                await log_request(
                    session=session,
                    tenant_id=context.tenant_id,
                    api_key_prefix=context.api_key_prefix,
                    module=module,
                    http_status=status_code,
                    latency_ms=latency_ms,
                    request_id=request_id,
                )
            if state_redis is None:
                await redis.aclose()
            await session.close()


async def validate_api_key(token: str, session: AsyncSession, redis: Redis) -> TenantContext:
    """Validate API key using Redis cache first, then metadata-only DB fallback."""
    key_hash = hash_api_key(token)
    cache_key = f"api_key:{key_hash}"
    cached = await redis.get(cache_key)
    if cached:
        data = json.loads(cached)
        return TenantContext(
            tenant_id=UUID(data["tenant_id"]),
            api_key_prefix=data["api_key_prefix"],
            plan_tier=data["plan_tier"],
        )

    stmt: Select[tuple[APIKey, Tenant]] = (
        select(APIKey, Tenant)
        .join(Tenant, APIKey.tenant_id == Tenant.id)
        .where(APIKey.key_hash == key_hash, APIKey.is_active.is_(True), Tenant.is_active.is_(True))
    )
    result = await session.execute(stmt)
    row = result.one_or_none()
    if row is None:
        raise HTTPException(status_code=401, detail="Invalid or missing API key.")

    api_key, tenant = row
    api_key.last_used_at = datetime.now(UTC)
    context = TenantContext(
        tenant_id=tenant.id,
        api_key_prefix=api_key.key_prefix,
        plan_tier=api_key.plan_tier,
    )
    await session.commit()
    await redis.setex(
        cache_key,
        300,
        json.dumps(
            {
                "tenant_id": str(context.tenant_id),
                "api_key_prefix": context.api_key_prefix,
                "plan_tier": context.plan_tier,
            }
        ),
    )
    return context


async def enforce_monthly_quota(redis: Redis, tenant_id: UUID, plan_tier: str) -> None:
    """Enforce monthly quota with Redis counters only."""
    quota = MONTHLY_QUOTAS.get(plan_tier)
    if quota is None:
        return

    year_month = datetime.now(UTC).strftime("%Y%m")
    quota_key = f"quota:{tenant_id}:{year_month}"
    current = await redis.get(quota_key)
    if current is not None and int(current) >= quota:
        raise HTTPException(
            status_code=429,
            detail="Monthly quota exceeded.",
            headers={"X-Quota-Reset": _next_month_reset_iso()},
        )
    count = await redis.incr(quota_key)
    if count == 1:
        await redis.expire(quota_key, 31 * 24 * 60 * 60)


async def get_current_month_usage(session: AsyncSession, tenant_id: UUID) -> int:
    """Return current month usage from metadata-only UsageLog rows."""
    now = datetime.now(UTC)
    month_start = datetime(now.year, now.month, 1, tzinfo=UTC)
    stmt = select(func.count()).select_from(UsageLog).where(
        UsageLog.tenant_id == tenant_id,
        UsageLog.timestamp >= month_start,
    )
    result = await session.execute(stmt)
    return int(result.scalar_one())


def _is_public_path(path: str) -> bool:
    return any(path.endswith(suffix) or suffix in path for suffix in PUBLIC_PATH_SUFFIXES)


def _request_id_from_header(raw_request_id: str | None) -> UUID:
    if raw_request_id:
        try:
            return UUID(raw_request_id)
        except ValueError:
            pass
    return uuid4()


def _module_from_path(path: str) -> str:
    parts = [part for part in path.split("/") if part]
    if "api" in parts:
        parts = parts[parts.index("api") + 2 :]
    if not parts:
        return "unknown"
    return ".".join(part.replace("-", "_") for part in parts)


def _next_month_reset_iso() -> str:
    now = datetime.now(UTC)
    year = now.year + (1 if now.month == 12 else 0)
    month = 1 if now.month == 12 else now.month + 1
    return datetime(year, month, 1, tzinfo=UTC).isoformat().replace("+00:00", "Z")


def display_prefix_for_key(key: str) -> str:
    """Return masked key prefix for display-only responses."""
    return mask_api_key(key)
