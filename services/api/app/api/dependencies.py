"""API dependencies exposing configured managers and services from app state."""

from __future__ import annotations

from collections.abc import AsyncIterator

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.database import DatabaseManager
from app.core.redis import RedisManager
from app.services.system_status import SystemStatusService


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_database_manager(request: Request) -> DatabaseManager:
    return request.app.state.database


def get_redis_manager(request: Request) -> RedisManager:
    return request.app.state.redis


async def get_db_session(request: Request) -> AsyncIterator[AsyncSession]:
    db: DatabaseManager = request.app.state.database
    async for session in db.session():
        yield session


def get_status_service(request: Request) -> SystemStatusService:
    return request.app.state.status_service
