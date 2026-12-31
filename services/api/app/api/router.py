"""Top-level API router mounting root, health, and versioned endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies import get_app_settings, get_status_service
from app.core.config import Settings
from app.core.logging import request_id_ctx
from app.schemas.common import ApiResponse, HealthPayload, RootInfo
from app.services.system_status import SystemStatusService
from app.utils.time import utc_now_iso

system_router = APIRouter(tags=["Platform"])


@system_router.get(
    "/",
    response_model=ApiResponse[RootInfo],
    summary="API root information",
)
async def get_root_info(
    settings: Settings = Depends(get_app_settings),
) -> ApiResponse[RootInfo]:
    info = RootInfo(
        name=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        api_v1_prefix=settings.api_v1_prefix,
        docs_url="/docs",
        openapi_url="/openapi.json",
        health_url="/health",
        status_url=f"{settings.api_v1_prefix}/status",
    )
    return ApiResponse[RootInfo](
        data=info,
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )


@system_router.get(
    "/health",
    response_model=ApiResponse[HealthPayload],
    summary="Service health check",
    description=(
        "Performs real connectivity probes against configured PostgreSQL and "
        "Redis instances. Reports 'not_configured' when URLs are unset and "
        "'degraded' if a configured dependency is unreachable."
    ),
)
async def get_health(
    status_service: SystemStatusService = Depends(get_status_service),
) -> ApiResponse[HealthPayload]:
    payload = await status_service.get_health()
    return ApiResponse[HealthPayload](
        data=payload,
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )
