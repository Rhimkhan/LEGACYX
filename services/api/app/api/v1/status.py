"""Version 1 API endpoints under /api/v1."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies import get_status_service
from app.core.logging import request_id_ctx
from app.schemas.common import ApiResponse, StatusPayload
from app.services.system_status import SystemStatusService
from app.utils.time import utc_now_iso

router = APIRouter(tags=["System Status"])


@router.get(
    "/status",
    response_model=ApiResponse[StatusPayload],
    summary="Get real platform status",
    description=(
        "Returns live API runtime metadata, real dependency probe states "
        "(PostgreSQL and Redis), and modules pending future implementation."
    ),
)
async def get_status(
    status_service: SystemStatusService = Depends(get_status_service),
) -> ApiResponse[StatusPayload]:
    payload = await status_service.get_status()
    return ApiResponse[StatusPayload](
        data=payload,
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )
