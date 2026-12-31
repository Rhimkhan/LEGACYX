"""Automated test suite for LEGACYX FastAPI foundation."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.core.exceptions import AppError
from app.main import create_app
from app.utils.time import redact_url_credentials


@pytest.fixture
def test_settings() -> Settings:
    """Isolated settings with no external DB or Redis configured."""
    return Settings(
        app_env="test",
        database_url=None,
        redis_url=None,
        log_level="WARNING",
        cors_origins=["http://localhost:3000"],
        _env_file=None,
    )


@pytest.fixture
async def client(test_settings: Settings) -> AsyncClient:
    app = create_app(test_settings)
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac


async def test_root_endpoint(client: AsyncClient) -> None:
    response = await client.get("/")
    assert response.status_code == 200
    assert response.headers.get("x-request-id")
    assert response.headers.get("x-content-type-options") == "nosniff"
    assert response.headers.get("x-frame-options") == "DENY"

    body = response.json()
    assert body["success"] is True
    assert body["data"]["name"] == "LEGACYX API"
    assert body["data"]["api_v1_prefix"] == "/api/v1"
    assert body["data"]["docs_url"] == "/docs"
    assert body["data"]["health_url"] == "/health"
    assert body["data"]["status_url"] == "/api/v1/status"
    assert body["timestamp"]


async def test_health_endpoint_unconfigured_dependencies(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200

    body = response.json()
    assert body["success"] is True
    data = body["data"]
    assert data["status"] == "ok"
    assert data["checks"]["postgresql"]["status"] == "not_configured"
    assert data["checks"]["redis"]["status"] == "not_configured"
    assert data["uptime_seconds"] >= 0


async def test_v1_status_endpoint(client: AsyncClient) -> None:
    response = await client.get("/api/v1/status", headers={"X-Request-ID": "req-test-123"})
    assert response.status_code == 200
    assert response.headers["x-request-id"] == "req-test-123"

    body = response.json()
    assert body["success"] is True
    assert body["request_id"] == "req-test-123"
    data = body["data"]
    assert data["environment"] == "test"
    assert data["dependencies"]["postgresql"]["status"] == "not_configured"
    assert data["dependencies"]["redis"]["status"] == "not_configured"
    assert "github_integration" in data["pending_modules"]


async def test_health_reports_degraded_when_configured_db_unreachable() -> None:
    settings = Settings(
        app_env="test",
        database_url="postgresql+asyncpg://user:secret@127.0.0.1:1/legacyx_missing",
        redis_url="redis://127.0.0.1:1/0",
        dependency_check_timeout_seconds=0.5,
        log_level="WARNING",
        _env_file=None,
    )
    app = create_app(settings)
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/health")

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["status"] == "degraded"
    assert data["checks"]["postgresql"]["status"] == "unreachable"
    assert data["checks"]["redis"]["status"] == "unreachable"
    # Ensure credentials are never echoed in error details
    assert "secret" not in str(data)


async def test_openapi_and_swagger_docs_enabled(client: AsyncClient) -> None:
    openapi = await client.get("/openapi.json")
    assert openapi.status_code == 200
    paths = openapi.json()["paths"]
    assert "/" in paths
    assert "/health" in paths
    assert "/api/v1/status" in paths
    # Verify no fake repository analysis endpoints exist
    assert "/api/v1/repositories" not in paths

    docs = await client.get("/docs")
    assert docs.status_code == 200
    assert "swagger" in docs.text.lower()


async def test_cors_headers_for_allowed_origin(client: AsyncClient) -> None:
    response = await client.options(
        "/api/v1/status",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"


async def test_standardized_404_error_response(client: AsyncClient) -> None:
    response = await client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "HTTP_404"
    assert body["request_id"]


async def test_custom_app_error_handler(test_settings: Settings) -> None:
    app = create_app(test_settings)

    @app.get("/_boom")
    async def boom() -> None:
        raise AppError("Controlled error", code="SAMPLE_ERR", status_code=409)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/_boom")

    assert response.status_code == 409
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "SAMPLE_ERR"
    assert body["error"]["message"] == "Controlled error"


def test_config_parses_comma_separated_cors() -> None:
    settings = Settings(
        cors_origins="http://localhost:3000, https://app.example.com",
        _env_file=None,
    )
    assert settings.cors_origins == ["http://localhost:3000", "https://app.example.com"]


def test_url_credential_redaction() -> None:
    redacted = redact_url_credentials("postgresql+asyncpg://admin:supersecret@db:5432/legacyx")
    assert "supersecret" not in redacted
    assert "admin" not in redacted
    assert "db:5432/legacyx" in redacted
