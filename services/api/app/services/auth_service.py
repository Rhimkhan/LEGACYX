"""Authentication, session management, and refresh-token rotation service."""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from fastapi import status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import AppError
from app.core.security import (
    create_access_token,
    ensure_utc,
    generate_refresh_token,
    hash_opaque_token,
    hash_password,
    needs_password_rehash,
    verify_password,
)
from app.models.auth import (
    Organization,
    OrgMembership,
    RefreshToken,
    Role,
    User,
    UserSession,
)
from app.schemas.auth import (
    AuthResponse,
    OrgSummary,
    SessionSummary,
    TokenPair,
    UserSummary,
)
from app.services.audit_service import record_audit_event


def normalize_email(email: str) -> str:
    return email.strip().lower()


def slugify_org_name(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-") or "org"
    return f"{base[:100]}-{uuid4().hex[:8]}"


def _validate_password_policy(settings: Settings, password: str) -> None:
    if len(password) < settings.password_min_length:
        raise AppError(
            f"Password must be at least {settings.password_min_length} characters long.",
            code="WEAK_PASSWORD",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    has_upper = any(c.isupper() for c in password)
    has_lower = any(c.islower() for c in password)
    has_digit = any(c.isdigit() for c in password)
    if not (has_upper and has_lower and has_digit):
        raise AppError(
            "Password must include uppercase, lowercase, and numeric characters.",
            code="WEAK_PASSWORD",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


async def _issue_session_and_tokens(
    db: AsyncSession,
    settings: Settings,
    *,
    user: User,
    org: Organization,
    role: Role,
    ip_address: str | None,
    user_agent: str | None,
) -> tuple[UserSession, TokenPair]:
    now = datetime.now(UTC)
    family_id = uuid4()
    refresh_expires = now + timedelta(days=settings.jwt_refresh_token_expire_days)

    session = UserSession(
        user_id=user.id,
        org_id=org.id,
        token_family_id=family_id,
        ip_address=ip_address,
        user_agent=(user_agent or "")[:300] or None,
        created_at=now,
        last_used_at=now,
        expires_at=refresh_expires,
    )
    db.add(session)
    await db.flush()

    raw_refresh = generate_refresh_token()
    refresh_row = RefreshToken(
        session_id=session.id,
        user_id=user.id,
        family_id=family_id,
        token_hash=hash_opaque_token(raw_refresh),
        created_at=now,
        expires_at=refresh_expires,
    )
    db.add(refresh_row)
    await db.flush()

    access_token, expires_in, _ = create_access_token(
        settings,
        user_id=user.id,
        session_id=session.id,
        org_id=org.id,
        role=role.value,
    )
    pair = TokenPair(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=expires_in,
        session_id=session.id,
        active_org_id=org.id,
        active_role=role,
    )
    return session, pair


async def _revoke_family_and_session(
    db: AsyncSession,
    *,
    family_id: UUID,
    session_id: UUID,
    reason: str,
) -> None:
    now = datetime.now(UTC)
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    await db.execute(
        update(UserSession)
        .where(UserSession.id == session_id, UserSession.revoked_at.is_(None))
        .values(revoked_at=now, revoked_reason=reason)
    )


async def register_user(
    db: AsyncSession,
    settings: Settings,
    *,
    email: str,
    password: str,
    full_name: str,
    organization_name: str | None,
    ip_address: str | None,
    user_agent: str | None,
) -> AuthResponse:
    normalized = normalize_email(email)
    _validate_password_policy(settings, password)

    existing = (await db.execute(select(User).where(User.email == normalized))).scalar_one_or_none()
    if existing is not None:
        raise AppError(
            "An account with this email already exists.",
            code="EMAIL_ALREADY_EXISTS",
            status_code=status.HTTP_409_CONFLICT,
        )

    user = User(
        email=normalized,
        full_name=full_name.strip(),
        password_hash=hash_password(password),
        is_active=True,
    )
    db.add(user)
    await db.flush()

    org_name = (organization_name or f"{full_name.strip()}'s Workspace").strip()[:120]
    org = Organization(name=org_name, slug=slugify_org_name(org_name))
    db.add(org)
    await db.flush()

    membership = OrgMembership(
        org_id=org.id,
        user_id=user.id,
        role=Role.ORG_ADMIN.value,
    )
    db.add(membership)
    await db.flush()

    session, tokens = await _issue_session_and_tokens(
        db,
        settings,
        user=user,
        org=org,
        role=Role.ORG_ADMIN,
        ip_address=ip_address,
        user_agent=user_agent,
    )

    await record_audit_event(
        db,
        action="auth.register",
        resource_type="user",
        resource_id=str(user.id),
        org_id=org.id,
        actor_user_id=user.id,
        ip_address=ip_address,
        details={"session_id": str(session.id), "role": Role.ORG_ADMIN.value},
    )
    await db.commit()

    return AuthResponse(
        user=UserSummary.model_validate(user),
        organization=OrgSummary(
            id=org.id,
            name=org.name,
            slug=org.slug,
            role=Role.ORG_ADMIN,
            created_at=org.created_at,
        ),
        tokens=tokens,
    )


async def login_user(
    db: AsyncSession,
    settings: Settings,
    *,
    email: str,
    password: str,
    org_id: UUID | None,
    ip_address: str | None,
    user_agent: str | None,
) -> AuthResponse:
    normalized = normalize_email(email)
    user = (await db.execute(select(User).where(User.email == normalized))).scalar_one_or_none()

    if user is None or not user.is_active or not verify_password(password, user.password_hash):
        await record_audit_event(
            db,
            action="auth.login.failed",
            resource_type="user",
            resource_id=str(user.id) if user else None,
            actor_user_id=user.id if user else None,
            outcome="failure",
            ip_address=ip_address,
            details={"email": normalized},
        )
        await db.commit()
        raise AppError(
            "Invalid email or password.",
            code="INVALID_CREDENTIALS",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    if needs_password_rehash(user.password_hash):
        user.password_hash = hash_password(password)

    memberships_query = (
        select(OrgMembership, Organization)
        .join(Organization, Organization.id == OrgMembership.org_id)
        .where(OrgMembership.user_id == user.id)
        .order_by(OrgMembership.created_at.asc())
    )
    rows = (await db.execute(memberships_query)).all()
    if not rows:
        raise AppError(
            "User has no active organization membership.",
            code="NO_ORG_MEMBERSHIP",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    selected = None
    if org_id is not None:
        selected = next((row for row in rows if row[1].id == org_id), None)
        if selected is None:
            raise AppError(
                "Not a member of the requested organization.",
                code="FORBIDDEN_ORG",
                status_code=status.HTTP_403_FORBIDDEN,
            )
    else:
        selected = rows[0]

    membership, org = selected
    role = Role(membership.role)

    session, tokens = await _issue_session_and_tokens(
        db,
        settings,
        user=user,
        org=org,
        role=role,
        ip_address=ip_address,
        user_agent=user_agent,
    )

    await record_audit_event(
        db,
        action="auth.login.success",
        resource_type="session",
        resource_id=str(session.id),
        org_id=org.id,
        actor_user_id=user.id,
        ip_address=ip_address,
        details={"role": role.value},
    )
    await db.commit()

    return AuthResponse(
        user=UserSummary.model_validate(user),
        organization=OrgSummary(
            id=org.id,
            name=org.name,
            slug=org.slug,
            role=role,
            created_at=org.created_at,
        ),
        tokens=tokens,
    )


async def rotate_refresh_token(
    db: AsyncSession,
    settings: Settings,
    *,
    raw_refresh_token: str,
    ip_address: str | None,
) -> TokenPair:
    now = datetime.now(UTC)
    digest = hash_opaque_token(raw_refresh_token)
    token_row = (
        await db.execute(select(RefreshToken).where(RefreshToken.token_hash == digest))
    ).scalar_one_or_none()

    if token_row is None:
        raise AppError(
            "Invalid refresh token.",
            code="INVALID_REFRESH_TOKEN",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    session = (
        await db.execute(select(UserSession).where(UserSession.id == token_row.session_id))
    ).scalar_one_or_none()
    if session is None:
        raise AppError(
            "Associated session no longer exists.",
            code="SESSION_INVALID",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    # Reuse detection: an already-used token replayed triggers full family + session revocation.
    if token_row.used_at is not None:
        await _revoke_family_and_session(
            db,
            family_id=token_row.family_id,
            session_id=session.id,
            reason="refresh_token_reuse_detected",
        )
        await record_audit_event(
            db,
            action="auth.refresh.reuse_detected",
            resource_type="session",
            resource_id=str(session.id),
            org_id=session.org_id,
            actor_user_id=token_row.user_id,
            outcome="denied",
            ip_address=ip_address,
            details={"family_id": str(token_row.family_id)},
        )
        await db.commit()
        raise AppError(
            "Refresh token reuse detected. Session revoked.",
            code="REFRESH_TOKEN_REUSE",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    if (
        token_row.revoked_at is not None
        or session.revoked_at is not None
        or ensure_utc(token_row.expires_at) <= now
        or ensure_utc(session.expires_at) <= now
    ):
        raise AppError(
            "Refresh token or session is expired or revoked.",
            code="SESSION_EXPIRED",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    membership = (
        await db.execute(
            select(OrgMembership).where(
                OrgMembership.org_id == session.org_id,
                OrgMembership.user_id == session.user_id,
            )
        )
    ).scalar_one_or_none()
    user = (await db.execute(select(User).where(User.id == session.user_id))).scalar_one_or_none()
    if membership is None or user is None or not user.is_active:
        await _revoke_family_and_session(
            db,
            family_id=token_row.family_id,
            session_id=session.id,
            reason="account_or_membership_inactive",
        )
        await db.commit()
        raise AppError(
            "Account or membership is no longer active.",
            code="ACCOUNT_INACTIVE",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    # Rotate token inside same family
    new_raw = generate_refresh_token()
    new_expires = now + timedelta(days=settings.jwt_refresh_token_expire_days)
    new_row = RefreshToken(
        session_id=session.id,
        user_id=user.id,
        family_id=token_row.family_id,
        token_hash=hash_opaque_token(new_raw),
        created_at=now,
        expires_at=new_expires,
    )
    db.add(new_row)
    await db.flush()

    token_row.used_at = now
    token_row.replaced_by_id = new_row.id
    session.last_used_at = now
    session.expires_at = new_expires

    role = Role(membership.role)
    access_token, expires_in, _ = create_access_token(
        settings,
        user_id=user.id,
        session_id=session.id,
        org_id=session.org_id,
        role=role.value,
    )

    await record_audit_event(
        db,
        action="auth.refresh.rotated",
        resource_type="session",
        resource_id=str(session.id),
        org_id=session.org_id,
        actor_user_id=user.id,
        ip_address=ip_address,
        details={"family_id": str(token_row.family_id)},
    )
    await db.commit()

    return TokenPair(
        access_token=access_token,
        refresh_token=new_raw,
        expires_in=expires_in,
        session_id=session.id,
        active_org_id=session.org_id,
        active_role=role,
    )


async def logout_session(
    db: AsyncSession,
    *,
    session: UserSession,
    user_id: UUID,
    ip_address: str | None,
) -> None:
    await _revoke_family_and_session(
        db,
        family_id=session.token_family_id,
        session_id=session.id,
        reason="user_logout",
    )
    await record_audit_event(
        db,
        action="auth.logout",
        resource_type="session",
        resource_id=str(session.id),
        org_id=session.org_id,
        actor_user_id=user_id,
        ip_address=ip_address,
    )
    await db.commit()


async def logout_all_sessions(
    db: AsyncSession,
    *,
    user_id: UUID,
    org_id: UUID,
    ip_address: str | None,
    except_session_id: UUID | None = None,
) -> int:
    now = datetime.now(UTC)
    stmt = select(UserSession).where(
        UserSession.user_id == user_id,
        UserSession.revoked_at.is_(None),
    )
    if except_session_id is not None:
        stmt = stmt.where(UserSession.id != except_session_id)
    sessions = (await db.execute(stmt)).scalars().all()
    for sess in sessions:
        await _revoke_family_and_session(
            db,
            family_id=sess.token_family_id,
            session_id=sess.id,
            reason="logout_all",
        )
    await record_audit_event(
        db,
        action="auth.logout_all",
        resource_type="user",
        resource_id=str(user_id),
        org_id=org_id,
        actor_user_id=user_id,
        ip_address=ip_address,
        details={"revoked_count": len(sessions), "timestamp": now.isoformat()},
    )
    await db.commit()
    return len(sessions)


async def list_user_sessions(
    db: AsyncSession,
    *,
    user_id: UUID,
    current_session_id: UUID,
) -> list[SessionSummary]:
    rows = (
        (
            await db.execute(
                select(UserSession)
                .where(UserSession.user_id == user_id)
                .order_by(UserSession.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    return [
        SessionSummary(
            id=row.id,
            org_id=row.org_id,
            ip_address=row.ip_address,
            user_agent=row.user_agent,
            created_at=row.created_at,
            last_used_at=row.last_used_at,
            expires_at=row.expires_at,
            revoked_at=row.revoked_at,
            is_current=row.id == current_session_id,
        )
        for row in rows
    ]


async def revoke_user_session(
    db: AsyncSession,
    *,
    user_id: UUID,
    target_session_id: UUID,
    org_id: UUID,
    ip_address: str | None,
) -> None:
    session = (
        await db.execute(
            select(UserSession).where(
                UserSession.id == target_session_id,
                UserSession.user_id == user_id,
            )
        )
    ).scalar_one_or_none()
    if session is None:
        raise AppError(
            "Session not found.",
            code="SESSION_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    await _revoke_family_and_session(
        db,
        family_id=session.token_family_id,
        session_id=session.id,
        reason="revoked_by_user",
    )
    await record_audit_event(
        db,
        action="auth.session_revoked",
        resource_type="session",
        resource_id=str(session.id),
        org_id=org_id,
        actor_user_id=user_id,
        ip_address=ip_address,
    )
    await db.commit()


async def change_user_password(
    db: AsyncSession,
    settings: Settings,
    *,
    user: User,
    current_session_id: UUID,
    org_id: UUID,
    current_password: str,
    new_password: str,
    ip_address: str | None,
) -> int:
    if not verify_password(current_password, user.password_hash):
        await record_audit_event(
            db,
            action="auth.password_change_failed",
            resource_type="user",
            resource_id=str(user.id),
            org_id=org_id,
            actor_user_id=user.id,
            outcome="failure",
            ip_address=ip_address,
        )
        await db.commit()
        raise AppError(
            "Current password is incorrect.",
            code="INVALID_CREDENTIALS",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    _validate_password_policy(settings, new_password)
    if verify_password(new_password, user.password_hash):
        raise AppError(
            "New password must differ from the current password.",
            code="PASSWORD_UNCHANGED",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    user.password_hash = hash_password(new_password)
    await db.flush()

    revoked_count = await logout_all_sessions(
        db,
        user_id=user.id,
        org_id=org_id,
        ip_address=ip_address,
        except_session_id=current_session_id,
    )
    await record_audit_event(
        db,
        action="auth.password_changed",
        resource_type="user",
        resource_id=str(user.id),
        org_id=org_id,
        actor_user_id=user.id,
        ip_address=ip_address,
        details={"other_sessions_revoked": revoked_count},
    )
    await db.commit()
    return revoked_count


async def list_user_organizations(db: AsyncSession, *, user_id: UUID) -> list[OrgSummary]:
    rows = (
        await db.execute(
            select(OrgMembership, Organization)
            .join(Organization, Organization.id == OrgMembership.org_id)
            .where(OrgMembership.user_id == user_id)
            .order_by(Organization.created_at.asc())
        )
    ).all()
    return [
        OrgSummary(
            id=org.id,
            name=org.name,
            slug=org.slug,
            role=Role(membership.role),
            created_at=org.created_at,
        )
        for membership, org in rows
    ]
