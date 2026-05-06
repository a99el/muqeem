import time
from typing import Any, Protocol

from fastapi import HTTPException, status


class RedisCounter(Protocol):
    def incr(self, name: str) -> Any: ...

    def expire(self, name: str, time: int) -> Any: ...


RATE_LIMITS_PER_MINUTE = {
    "sandbox": 10,
    "professional": 60,
    "enterprise": None,
}


async def enforce_rate_limit(
    redis: RedisCounter,
    api_key_prefix: str,
    plan_tier: str,
    now: int | None = None,
) -> None:
    """Redis sliding-window limiter keyed by API key prefix and current minute epoch."""
    limit = RATE_LIMITS_PER_MINUTE.get(plan_tier)
    if limit is None:
        return

    current_time = int(now if now is not None else time.time())
    current_minute_epoch = current_time // 60
    redis_key = f"rate:{api_key_prefix}:{current_minute_epoch}"
    count = await redis.incr(redis_key)
    if count == 1:
        await redis.expire(redis_key, 60)
    if count > limit:
        retry_after = 60 - (current_time % 60)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded.",
            headers={"Retry-After": str(retry_after)},
        )
