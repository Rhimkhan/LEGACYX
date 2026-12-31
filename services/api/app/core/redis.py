"""Async Redis connection management and health probing."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass

from redis.asyncio import Redis

from app.core.config import Settings
from app.core.logging import get_logger
from app.utils.time import redact_url_credentials

logger = get_logger(__name__)


@dataclass
class RedisCheckResult:
    status: str  # "connected" | "not_configured" | "unreachable"
    latency_ms: float | None = None
    detail: str | None = None


class RedisManager:
    """Manages lifecycle and health checks for the async Redis client."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client: Redis | None = None

    @property
    def is_configured(self) -> bool:
        return bool(self._settings.redis_url)

    @property
    def client(self) -> Redis | None:
        return self._client

    def init(self) -> None:
        """Initialize the Redis client if REDIS_URL is configured."""
        if not self._settings.redis_url:
            logger.info("REDIS_URL is not configured; skipping Redis client creation.")
            return

        if self._client is not None:
            return

        timeout = self._settings.dependency_check_timeout_seconds
        self._client = Redis.from_url(
            self._settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
            socket_connect_timeout=timeout,
            socket_timeout=timeout,
        )
        logger.info(
            "Redis client initialized",
            extra={"redis_target": redact_url_credentials(self._settings.redis_url)},
        )

    async def close(self) -> None:
        """Close the Redis connection pool cleanly on shutdown."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None
            logger.info("Redis client closed.")

    async def check_health(self) -> RedisCheckResult:
        """Execute a real PING probe against the configured Redis instance."""
        if not self.is_configured or self._client is None:
            return RedisCheckResult(
                status="not_configured",
                detail="REDIS_URL is not set.",
            )

        started = time.perf_counter()
        try:
            async with asyncio.timeout(self._settings.dependency_check_timeout_seconds):
                await self._client.ping()
            latency = round((time.perf_counter() - started) * 1000, 2)
            return RedisCheckResult(status="connected", latency_ms=latency)
        except Exception as exc:
            latency = round((time.perf_counter() - started) * 1000, 2)
            logger.warning(
                "Redis health check failed",
                extra={"exception_type": type(exc).__name__, "latency_ms": latency},
            )
            return RedisCheckResult(
                status="unreachable",
                latency_ms=latency,
                detail=f"{type(exc).__name__}: unable to reach configured Redis instance.",
            )
