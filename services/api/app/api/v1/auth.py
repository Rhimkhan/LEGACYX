"""Authentication, profile, refresh-token rotation, and session management endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth_deps import AuthContext, get_auth_context, get_client_ip
from app.api.dependencies import get_app_settings, get_db_session
from app.core.config import Settings
from app.core.logging import request_id_ctx
from app.schemas.auth import (
    AuthResponse,
    ChangePasswordRequest,
    LoginRequest,
    ProfileUpdateRequest,
    RefreshRequest,
    RegisterRequest,
    SessionSummary,
    TokenPair,
    UserProfileResponse,
    UserSummary,
)
from app.schemas.common import ApiResponse
from app.services.audit_service import record_audit_event
from app.services.auth_service import (
    change_user_password,
    list_user_organizations,
    list_user_sessions,
    login_user,
    logout_all_sessions,
    logout_session,
    register_user,
    revoke_user_session,
    rotate_refresh_token,
)
from app.utils.time import utc_now_iso

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=ApiResponse[AuthResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user and initial organization",
)
async def register(
    body: RegisterRequest,
    request: Request,
    settings: Settings = Depends(get_app_settings),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[AuthResponse]:
    result = await register_user(
        db,
        settings,
        email=body.email,
        password=body.password,
        full_name=body.full_name,
        organization_name=body.organization_name,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    return ApiResponse[AuthResponse](
        data=result,
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )


@router.post(
    "/login",
    response_model=ApiResponse[AuthResponse],
    summary="Authenticate and issue access + refresh tokens",
)
async def login(
    body: LoginRequest,
    request: Request,
    settings: Settings = Depends(get_app_settings),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[AuthResponse]:
    result = await login_user(
        db,
        settings,
        email=body.email,
        password=body.password,
        org_id=body.org_id,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    return ApiResponse[AuthResponse](
        data=result,
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )


@router.post(
    "/refresh",
    response_model=ApiResponse[TokenPair],
    summary="Rotate refresh token and issue a new access token",
)
async def refresh(
    body: RefreshRequest,
    request: Request,
    settings: Settings = Depends(get_app_settings),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[TokenPair]:
    tokens = await rotate_refresh_token(
        db,
        settings,
        raw_refresh_token=body.refresh_token,
        ip_address=get_client_ip(request),
    )
    return ApiResponse[TokenPair](
        data=tokens,
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )


@router.post(
    "/logout",
    response_model=ApiResponse[dict[str, str]],
    summary="Logout and revoke the current session",
)
async def logout(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[dict[str, str]]:
    await logout_session(
        db,
        session=ctx.session,
        user_id=ctx.user.id,
        ip_address=ctx.ip_address,
    )
    return ApiResponse[dict[str, str]](
        data={"status": "logged_out"},
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )


@router.post(
    "/logout-all",
    response_model=ApiResponse[dict[str, int]],
    summary="Revoke all active sessions for the current user",
)
async def logout_all(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[dict[str, int]]:
    revoked = await logout_all_sessions(
        db,
        user_id=ctx.user.id,
        org_id=ctx.active_org_id,
        ip_address=ctx.ip_address,
    )
    return ApiResponse[dict[str, int]](
        data={"revoked_sessions": revoked},
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )


@router.get(
    "/me",
    response_model=ApiResponse[UserProfileResponse],
    summary="Get authenticated user profile and organizations",
)
async def get_me(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[UserProfileResponse]:
    orgs = await list_user_organizations(db, user_id=ctx.user.id)
    profile = UserProfileResponse(
        user=UserSummary.model_validate(ctx.user),
        active_org_id=ctx.active_org_id,
        active_role=ctx.active_role,
        session_id=ctx.session.id,
        organizations=orgs,
    )
    return ApiResponse[UserProfileResponse](
        data=profile,
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )


@router.patch(
    "/me",
    response_model=ApiResponse[UserSummary],
    summary="Update authenticated user profile",
)
async def update_me(
    body: ProfileUpdateRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[UserSummary]:
    ctx.user.full_name = body.full_name.strip()
    await record_audit_event(
        db,
        action="auth.profile_updated",
        resource_type="user",
        resource_id=str(ctx.user.id),
        org_id=ctx.active_org_id,
        actor_user_id=ctx.user.id,
        ip_address=ctx.ip_address,
    )
    await db.commit()
    await db.refresh(ctx.user)
    return ApiResponse[UserSummary](
        data=UserSummary.model_validate(ctx.user),
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )


@router.post(
    "/change-password",
    response_model=ApiResponse[dict[str, int]],
    summary="Change password and revoke other active sessions",
)
async def change_password(
    body: ChangePasswordRequest,
    ctx: AuthContext = Depends(get_auth_context),
    settings: Settings = Depends(get_app_settings),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[dict[str, int]]:
    revoked = await change_user_password(
        db,
        settings,
        user=ctx.user,
        current_session_id=ctx.session.id,
        org_id=ctx.active_org_id,
        current_password=body.current_password,
        new_password=body.new_password,
        ip_address=ctx.ip_address,
    )
    return ApiResponse[dict[str, int]](
        data={"other_sessions_revoked": revoked},
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )


@router.get(
    "/sessions",
    response_model=ApiResponse[list[SessionSummary]],
    summary="List all sessions belonging to the current user",
)
async def get_sessions(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[list[SessionSummary]]:
    sessions = await list_user_sessions(
        db,
        user_id=ctx.user.id,
        current_session_id=ctx.session.id,
    )
    return ApiResponse[list[SessionSummary]](
        data=sessions,
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )


@router.delete(
    "/sessions/{session_id}",
    response_model=ApiResponse[dict[str, str]],
    summary="Revoke a specific session belonging to the current user",
)
async def delete_session(
    session_id: UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[dict[str, str]]:
    await revoke_user_session(
        db,
        user_id=ctx.user.id,
        target_session_id=session_id,
        org_id=ctx.active_org_id,
        ip_address=ctx.ip_address,
    )
    return ApiResponse[dict[str, str]](
        data={"status": "revoked", "session_id": str(session_id)},
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )
