from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.usage_log import UsageLog


async def log_request(
    session: AsyncSession,
    tenant_id: UUID,
    api_key_prefix: str,
    module: str,
    http_status: int,
    latency_ms: int,
    request_id: UUID,
) -> None:
    """Persist request metadata only; this signature accepts no payload/result fields."""
    session.add(
        UsageLog(
            tenant_id=tenant_id,
            api_key_prefix=api_key_prefix,
            module=module,
            http_status=http_status,
            latency_ms=latency_ms,
            request_id=request_id,
        )
    )
    await session.commit()

