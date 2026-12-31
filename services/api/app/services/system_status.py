"""Business service layer helpers for real platform health and status reporting."""

from __future__ import annotations

import platform
import time

from app.core.config import Settings
from app.core.database import DatabaseManager
from app.core.redis import RedisManager
from app.schemas.common import HealthPayload, ServiceCheck, StatusPayload

# Modules intentionally not yet implemented in Part 4 backend foundation.
PENDING_MODULES = [
    "github_integration",
    "repository_ingestion",
    "code_intelligence",
    "security_scanners",
    "ai_orchestration",
    "modernization_engine",
    "sandbox_verification",
    "report_engine",
]


def _overall_status(checks: dict[str, ServiceCheck]) -> str:
    """Return 'ok' if no configured dependency is unreachable, else 'degraded'."""
    if any(check.status == "unreachable" for check in checks.values()):
        return "degraded"
    return "ok"


class SystemStatusService:
    """Computes live status and real dependency probe outcomes."""

    def __init__(
        self,
        settings: Settings,
        database: DatabaseManager,
        redis: RedisManager,
        started_at_iso: str,
        started_monotonic: float,
    ) -> None:
        self._settings = settings
        self._database = database
        self._redis = redis
        self._started_at_iso = started_at_iso
        self._started_monotonic = started_monotonic

    @property
    def uptime_seconds(self) -> float:
        return round(max(0.0, time.monotonic() - self._started_monotonic), 3)

    async def probe_dependencies(self) -> dict[str, ServiceCheck]:
        db_result = await self._database.check_health()
        redis_result = await self._redis.check_health()
        return {
            "postgresql": ServiceCheck(
                status=db_result.status,  # type: ignore[arg-type]
                latency_ms=db_result.latency_ms,
                detail=db_result.detail,
            ),
            "redis": ServiceCheck(
                status=redis_result.status,  # type: ignore[arg-type]
                latency_ms=redis_result.latency_ms,
                detail=redis_result.detail,
            ),
        }

    async def get_health(self) -> HealthPayload:
        checks = await self.probe_dependencies()
        return HealthPayload(
            status=_overall_status(checks),  # type: ignore[arg-type]
            service=self._settings.app_name,
            version=self._settings.app_version,
            uptime_seconds=self.uptime_seconds,
            checks=checks,
        )

    async def get_status(self) -> StatusPayload:
        dependencies = await self.probe_dependencies()
        return StatusPayload(
            status=_overall_status(dependencies),  # type: ignore[arg-type]
            service=self._settings.app_name,
            version=self._settings.app_version,
            environment=self._settings.app_env,
            python_version=platform.python_version(),
            started_at=self._started_at_iso,
            uptime_seconds=self.uptime_seconds,
            dependencies=dependencies,
            pending_modules=list(PENDING_MODULES),
        )
