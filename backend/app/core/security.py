import hashlib
import secrets
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Header, HTTPException, Request, status

from app.core.config import get_settings


@dataclass(frozen=True)
class TenantContext:
    tenant_id: UUID
    api_key_prefix: str
    plan_tier: str


KEY_PREFIXES = {
    "sandbox": "mk_sandbox_",
    "professional": "mk_live_",
    "enterprise": "mk_ent_",
}


def generate_api_key(tier: str) -> str:
    """Generate plaintext API key shown once, never persisted."""
    try:
        prefix = KEY_PREFIXES[tier]
    except KeyError as exc:
        raise ValueError("Unsupported API key tier.") from exc
    return f"{prefix}{secrets.token_urlsafe(32)}"


def hash_api_key(key: str) -> str:
    """Return SHA-256 hex digest for DB/cache storage."""
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def mask_api_key(key: str) -> str:
    """Return display/log-safe key prefix only."""
    return f"{key[:10]}***"


async def require_api_key(
    request: Request,
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> None:
    settings = get_settings()
    if not settings.require_api_key:
        return

    if getattr(request.state, "tenant_context", None) is not None:
        return
    if settings.api_key and x_api_key == settings.api_key:
        return
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing API key.",
    )


def extract_bearer_token(authorization: str | None) -> str:
    """Extract Bearer token from Authorization header."""
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key.",
        )
    return token
