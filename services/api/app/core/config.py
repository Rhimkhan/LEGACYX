"""Central application configuration loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

# Look for a local services/api/.env first, then the monorepo root .env.
_API_ROOT = Path(__file__).resolve().parents[2]
_REPO_ROOT = _API_ROOT.parents[1] if len(_API_ROOT.parents) >= 2 else _API_ROOT


class Settings(BaseSettings):
    """Typed runtime settings with safe local defaults and zero embedded secrets."""

    model_config = SettingsConfigDict(
        env_file=(str(_REPO_ROOT / ".env"), str(_API_ROOT / ".env")),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application metadata
    app_name: str = "LEGACYX API"
    app_version: str = "0.1.0"
    app_description: str = (
        "Autonomous AI-powered enterprise legacy code modernization, intelligence, "
        "security and verification platform API."
    )
    app_env: Literal["development", "staging", "production", "test"] = "development"
    app_debug: bool = False
    app_host: str = "127.0.0.1"
    app_port: int = Field(default=8000, ge=1, le=65535)
    api_v1_prefix: str = "/api/v1"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    # CORS (comma-separated string or JSON list accepted via env)
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"]
    )
    cors_allow_credentials: bool = True
    cors_allow_methods: list[str] = Field(
        default_factory=lambda: ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
    )
    cors_allow_headers: list[str] = Field(
        default_factory=lambda: ["Authorization", "Content-Type", "X-Request-ID", "Idempotency-Key"]
    )

    # Database (PostgreSQL async SQLAlchemy URL; must be supplied via env for real DBs)
    database_url: str | None = None
    database_pool_size: int = Field(default=5, ge=1, le=50)
    database_max_overflow: int = Field(default=10, ge=0, le=50)
    database_pool_timeout: float = Field(default=10.0, gt=0)
    database_echo: bool = False
    dependency_check_timeout_seconds: float = Field(default=2.0, gt=0, le=30.0)

    # Redis
    redis_url: str | None = None

    # Authentication & JWT (loaded from env; never commit real secrets)
    jwt_secret_key: str | None = None
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    jwt_issuer: str = "legacyx-api"
    jwt_audience: str = "legacyx-clients"
    jwt_access_token_expire_minutes: int = Field(default=15, ge=1, le=120)
    jwt_refresh_token_expire_days: int = Field(default=7, ge=1, le=90)
    auth_auto_create_tables: bool = False
    password_min_length: int = Field(default=12, ge=8, le=128)

    # GitHub OAuth / App integration (least-privilege; loaded from env only)
    github_client_id: str | None = None
    github_client_secret: str | None = None
    github_oauth_redirect_uri: str = "http://localhost:3000/settings/github/callback"
    github_oauth_scopes: str = "read:user repo"
    github_api_base_url: str = "https://api.github.com"
    github_token_encryption_key: str | None = None
    github_webhook_secret: str | None = None
    github_oauth_state_ttl_minutes: int = Field(default=10, ge=1, le=60)
    github_request_timeout_seconds: float = Field(default=15.0, gt=0, le=60.0)
    github_snapshot_storage_dir: str = str(_API_ROOT / ".snapshots")
    github_max_archive_bytes: int = Field(default=50 * 1024 * 1024, ge=1024)
    github_max_archive_files: int = Field(default=10000, ge=1)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                import json

                parsed = json.loads(stripped)
                if isinstance(parsed, list):
                    return [str(item).strip() for item in parsed if str(item).strip()]
            return [origin.strip() for origin in stripped.split(",") if origin.strip()]
        return value

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
