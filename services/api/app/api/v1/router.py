"""Aggregated router for API v1."""

from fastapi import APIRouter

from app.api.v1.status import router as status_router

v1_router = APIRouter()
v1_router.include_router(status_router)
