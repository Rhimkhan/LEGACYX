"""FastAPI dependencies enforcing server-side JWT authentication and RBAC."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from fastapi import Depends, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_app_settings, get_db_session
from app.core.config import Settings
from app.core.exceptions import AppError
from app.core.security import decode_access_token, ensure_utc
from app.models.auth import OrgMembership, Role, User, UserSession
from app.services.audit_service import record_audit_event

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class AuthContext:
    user: User
    session: UserSession
    active_org_id: UUID
    active_role: Role
    ip_address: str | None


def get_client_ip(request: Request) -> str | None:
    if request.client:
        return request.client.host
    return None


async def get_auth_context(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    settings: Settings = Depends(get_app_settings),
    db: AsyncSession = Depends(get_db_session),
) -> AuthContext:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError(
            "Authentication required.",
            code="AUTHENTICATION_REQUIRED",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    payload = decode_access_token(settings, credentials.credentials)
    try:
        user_id = UUID(str(payload["sub"]))
        session_id = UUID(str(payload["sid"]))
        org_id = UUID(str(payload["org_id"]))
    except (ValueError, KeyError) as exc:
        raise AppError(
            "Invalid access token claims.",
            code="INVALID_TOKEN",
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc

    session = (
        await db.execute(select(UserSession).where(UserSession.id == session_id))
    ).scalar_one_or_none()
    now = datetime.now(UTC)
    if (
        session is None
        or session.user_id != user_id
        or session.revoked_at is not None
        or ensure_utc(session.expires_at) <= now
    ):
        raise AppError(
            "Session is expired or has been revoked.",
            code="SESSION_REVOKED",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if user is None or not user.is_active:
        raise AppError(
            "Account is inactive or not found.",
            code="ACCOUNT_INACTIVE",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    # Always resolve current role from the server-side DB (never blindly trust stale JWT claims).
    membership = (
        await db.execute(
            select(OrgMembership).where(
                OrgMembership.org_id == org_id,
                OrgMembership.user_id == user_id,
            )
        )
    ).scalar_one_or_none()
    if membership is None:
        raise AppError(
            "Organization membership is no longer active.",
            code="MEMBERSHIP_REVOKED",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    return AuthContext(
        user=user,
        session=session,
        active_org_id=org_id,
        active_role=Role(membership.role),
        ip_address=get_client_ip(request),
    )


def require_roles(*allowed_roles: Role):
    """Dependency factory enforcing server-side role checks in the active org."""

    allowed_set = set(allowed_roles)

    async def _dependency(
        ctx: AuthContext = Depends(get_auth_context),
        db: AsyncSession = Depends(get_db_session),
    ) -> AuthContext:
        if ctx.active_role not in allowed_set:
            await record_audit_event(
                db,
                action="authz.denied",
                resource_type="endpoint",
                org_id=ctx.active_org_id,
                actor_user_id=ctx.user.id,
                outcome="denied",
                ip_address=ctx.ip_address,
                details={
                    "actual_role": ctx.active_role.value,
                    "required_roles": sorted(r.value for r in allowed_set),
                },
            )
            await db.commit()
            raise AppError(
                "Insufficient role permissions.",
                code="FORBIDDEN",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        return ctx

    return _dependency
