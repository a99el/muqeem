from functools import lru_cache

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="MUQEEM_",
        case_sensitive=False,
        extra="ignore",
    )

    project_name: str = "Muqeem Enterprise Engine"
    version: str = "0.1.0"
    environment: str = Field(
        default="local",
        validation_alias=AliasChoices("ENVIRONMENT", "MUQEEM_ENVIRONMENT"),
    )
    api_v1_prefix: str = "/api/v1"

    require_api_key: bool = False
    api_key: str | None = None

    allowed_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])

    database_url: str = Field(
        default="postgresql+asyncpg://muqeem:muqeem_local_password@127.0.0.1:55432/muqeem",
        validation_alias=AliasChoices("DATABASE_URL", "MUQEEM_DATABASE_URL"),
    )
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        validation_alias=AliasChoices("REDIS_URL", "MUQEEM_REDIS_URL"),
    )
    secret_key: str = Field(
        default="dev-only-change-me",
        validation_alias=AliasChoices("SECRET_KEY", "MUQEEM_SECRET_KEY"),
    )
    admin_bearer_token: str = Field(
        default="dev-only-admin-token",
        validation_alias=AliasChoices("ADMIN_BEARER_TOKEN", "MUQEEM_ADMIN_BEARER_TOKEN"),
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
