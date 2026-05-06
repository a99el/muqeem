from redis.asyncio import Redis

from app.core.config import get_settings


def get_redis_client() -> Redis:
    """Return Redis client used for key cache, rate limits, and quotas."""
    settings = get_settings()
    return Redis.from_url(settings.redis_url, decode_responses=True)
