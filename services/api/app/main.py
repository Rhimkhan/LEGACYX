"""FastAPI application factory and entrypoint for LEGACYX API."""

from __future__ import annotations

import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import system_router
from app.api.v1.router import v1_router
from app.core.config import Settings, get_settings
from app.core.database import DatabaseManager
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.core.redis import RedisManager
from app.middleware.request_context import RequestContextMiddleware
from app.services.system_status import SystemStatusService
from app.utils.time import utc_now_iso

logger = get_logger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the LEGACYX FastAPI application."""
    cfg = settings or get_settings()
    configure_logging(cfg.log_level)

    database = DatabaseManager(cfg)
    redis = RedisManager(cfg)
    started_at_iso = utc_now_iso()
    started_monotonic = time.monotonic()
    status_service = SystemStatusService(
        settings=cfg,
        database=database,
        redis=redis,
        started_at_iso=started_at_iso,
        started_monotonic=started_monotonic,
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        logger.info(
            "Starting LEGACYX API",
            extra={"version": cfg.app_version, "environment": cfg.app_env},
        )
        database.init()
        if cfg.auth_auto_create_tables and database.is_configured:
            await database.create_tables()
        redis.init()
        try:
            yield
        finally:
            await redis.close()
            await database.dispose()
            logger.info("LEGACYX API shutdown complete.")

    app = FastAPI(
        title=cfg.app_name,
        version=cfg.app_version,
        description=cfg.app_description,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    app.state.settings = cfg
    app.state.database = database
    app.state.redis = redis
    app.state.status_service = status_service

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=cfg.cors_allow_credentials,
        allow_methods=cfg.cors_allow_methods,
        allow_headers=cfg.cors_allow_headers,
    )
    app.add_middleware(RequestContextMiddleware)

    register_exception_handlers(app)

    app.include_router(system_router)
    app.include_router(v1_router, prefix=cfg.api_v1_prefix)

    return app


app = create_app()
