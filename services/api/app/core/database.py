"""SQLAlchemy async database engine and session management."""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import Settings
from app.core.logging import get_logger
from app.utils.time import redact_url_credentials

logger = get_logger(__name__)


class Base(DeclarativeBase):
    """Shared SQLAlchemy declarative base.

    No business tables are defined in Part 4; concrete models will be added
    after schema approval.
    """


@dataclass
class DatabaseCheckResult:
    status: str  # "connected" | "not_configured" | "unreachable"
    latency_ms: float | None = None
    detail: str | None = None


class DatabaseManager:
    """Manages lifecycle, session factory, and health probes for PostgreSQL."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._engine: AsyncEngine | None = None
        self._session_factory: async_sessionmaker[AsyncSession] | None = None

    @property
    def is_configured(self) -> bool:
        return bool(self._settings.database_url)

    @property
    def engine(self) -> AsyncEngine | None:
        return self._engine

    @property
    def session_factory(self) -> async_sessionmaker[AsyncSession] | None:
        return self._session_factory

    def init(self) -> None:
        """Create the SQLAlchemy async engine if DATABASE_URL is configured."""
        if not self._settings.database_url:
            logger.info("DATABASE_URL is not configured; skipping database engine creation.")
            return

        if self._engine is not None:
            return

        url = self._settings.database_url
        kwargs: dict[str, object] = {
            "echo": self._settings.database_echo,
            "pool_pre_ping": True,
        }
        # SQLite (e.g. unit tests) does not accept QueuePool size arguments on StaticPool/NullPool.
        if not url.startswith("sqlite"):
            kwargs["pool_size"] = self._settings.database_pool_size
            kwargs["max_overflow"] = self._settings.database_max_overflow
            kwargs["pool_timeout"] = self._settings.database_pool_timeout

        self._engine = create_async_engine(url, **kwargs)
        if url.startswith("sqlite"):
            @event.listens_for(self._engine.sync_engine, "connect")
            def _enable_sqlite_fks(dbapi_connection, _connection_record) -> None:  # type: ignore[no-untyped-def]
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

        self._session_factory = async_sessionmaker(
            bind=self._engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )
        logger.info(
            "Database engine initialized",
            extra={"database_target": redact_url_credentials(url)},
        )

    async def create_tables(self) -> None:
        """Create registered SQLAlchemy tables (intended for dev/test bootstrapping)."""
        if self._engine is None:
            raise RuntimeError("Database is not configured (DATABASE_URL unset).")
        # Ensure all models are imported on metadata before create_all.
        import app.models  # noqa: F401

        async with self._engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def dispose(self) -> None:
        """Dispose the SQLAlchemy engine cleanly on shutdown."""
        if self._engine is not None:
            await self._engine.dispose()
            self._engine = None
            self._session_factory = None
            logger.info("Database engine disposed.")

    async def session(self) -> AsyncIterator[AsyncSession]:
        """Yield a managed AsyncSession or raise if DB is unconfigured."""
        if self._session_factory is None:
            raise RuntimeError("Database is not configured (DATABASE_URL unset).")
        async with self._session_factory() as session:
            yield session

    async def check_health(self) -> DatabaseCheckResult:
        """Execute a real SELECT 1 probe against the configured database."""
        if not self.is_configured or self._engine is None:
            return DatabaseCheckResult(
                status="not_configured",
                detail="DATABASE_URL is not set.",
            )

        started = time.perf_counter()
        try:
            async with asyncio.timeout(self._settings.dependency_check_timeout_seconds):
                async with self._engine.connect() as conn:
                    await conn.execute(text("SELECT 1"))
            latency = round((time.perf_counter() - started) * 1000, 2)
            return DatabaseCheckResult(status="connected", latency_ms=latency)
        except Exception as exc:
            latency = round((time.perf_counter() - started) * 1000, 2)
            logger.warning(
                "Database health check failed",
                extra={"exception_type": type(exc).__name__, "latency_ms": latency},
            )
            return DatabaseCheckResult(
                status="unreachable",
                latency_ms=latency,
                detail=f"{type(exc).__name__}: unable to reach configured database.",
            )
