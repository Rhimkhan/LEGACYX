"""Aggregated router for API v1."""

from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.github import router as github_router
from app.api.v1.orgs import router as orgs_router
from app.api.v1.status import router as status_router

v1_router = APIRouter()
v1_router.include_router(status_router)
v1_router.include_router(auth_router)
v1_router.include_router(orgs_router)
v1_router.include_router(github_router)
