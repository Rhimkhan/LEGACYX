"""Standardized API response, error, and system status Pydantic schemas."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

DependencyState = Literal["connected", "not_configured", "unreachable"]
OverallHealthState = Literal["ok", "degraded"]


class ApiResponse[T](BaseModel):
    """Consistent envelope returned by successful API endpoints."""

    success: Literal[True] = True
    data: T
    request_id: str | None = None
    timestamp: str


class ErrorDetail(BaseModel):
    """Structured error payload inside ErrorResponse."""

    code: str
    message: str
    details: Any = None


class ErrorResponse(BaseModel):
    """Consistent envelope returned by all error handlers."""

    success: Literal[False] = False
    error: ErrorDetail
    request_id: str | None = None
    timestamp: str


class ServiceCheck(BaseModel):
    """Real runtime health probe outcome for a backing dependency."""

    status: DependencyState
    latency_ms: float | None = None
    detail: str | None = None


class RootInfo(BaseModel):
    """Information returned by GET /."""

    name: str
    version: str
    environment: str
    api_v1_prefix: str
    docs_url: str
    openapi_url: str
    health_url: str
    status_url: str


class HealthPayload(BaseModel):
    """Information returned by GET /health."""

    status: OverallHealthState
    service: str
    version: str
    uptime_seconds: float
    checks: dict[str, ServiceCheck] = Field(default_factory=dict)


class StatusPayload(BaseModel):
    """Real application status returned by GET /api/v1/status."""

    status: OverallHealthState
    service: str
    version: str
    environment: str
    python_version: str
    started_at: str
    uptime_seconds: float
    dependencies: dict[str, ServiceCheck]
    pending_modules: list[str]
