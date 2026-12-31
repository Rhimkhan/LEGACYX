"""Organization, team, and RBAC membership management service."""

from __future__ import annotations

import json
from uuid import UUID

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.models.auth import (
    AuditLog,
    Organization,
    OrgMembership,
    Role,
    Team,
    TeamMembership,
    User,
)
from app.schemas.auth import (
    AuditLogEntry,
    OrgMemberSummary,
    OrgSummary,
    TeamSummary,
)
from app.services.audit_service import record_audit_event
from app.services.auth_service import normalize_email, slugify_org_name


async def get_membership_or_403(
    db: AsyncSession,
    *,
    org_id: UUID,
    user_id: UUID,
    allowed_roles: set[Role] | None = None,
    ip_address: str | None = None,
) -> OrgMembership:
    membership = (
        await db.execute(
            select(OrgMembership).where(
                OrgMembership.org_id == org_id,
                OrgMembership.user_id == user_id,
            )
        )
    ).scalar_one_or_none()
    if membership is None:
        await record_audit_event(
            db,
            action="authz.denied",
            resource_type="organization",
            resource_id=str(org_id),
            org_id=org_id,
            actor_user_id=user_id,
            outcome="denied",
            ip_address=ip_address,
            details={"reason": "not_org_member"},
        )
        await db.commit()
        raise AppError(
            "You do not have access to this organization.",
            code="FORBIDDEN",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    role = Role(membership.role)
    if allowed_roles is not None and role not in allowed_roles:
        await record_audit_event(
            db,
            action="authz.denied",
            resource_type="organization",
            resource_id=str(org_id),
            org_id=org_id,
            actor_user_id=user_id,
            outcome="denied",
            ip_address=ip_address,
            details={
                "actual_role": role.value,
                "required_roles": sorted(r.value for r in allowed_roles),
            },
        )
        await db.commit()
        raise AppError(
            "Insufficient role permissions for this operation.",
            code="FORBIDDEN",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    return membership


async def create_organization(
    db: AsyncSession,
    *,
    name: str,
    creator_user_id: UUID,
    ip_address: str | None,
) -> OrgSummary:
    org = Organization(name=name.strip(), slug=slugify_org_name(name))
    db.add(org)
    await db.flush()

    membership = OrgMembership(
        org_id=org.id,
        user_id=creator_user_id,
        role=Role.ORG_ADMIN.value,
    )
    db.add(membership)
    await db.flush()

    await record_audit_event(
        db,
        action="org.created",
        resource_type="organization",
        resource_id=str(org.id),
        org_id=org.id,
        actor_user_id=creator_user_id,
        ip_address=ip_address,
        details={"name": org.name},
    )
    await db.commit()

    return OrgSummary(
        id=org.id,
        name=org.name,
        slug=org.slug,
        role=Role.ORG_ADMIN,
        created_at=org.created_at,
    )


async def list_org_members(db: AsyncSession, *, org_id: UUID) -> list[OrgMemberSummary]:
    rows = (
        await db.execute(
            select(OrgMembership, User)
            .join(User, User.id == OrgMembership.user_id)
            .where(OrgMembership.org_id == org_id)
            .order_by(OrgMembership.created_at.asc())
        )
    ).all()
    return [
        OrgMemberSummary(
            membership_id=m.id,
            user_id=u.id,
            email=u.email,
            full_name=u.full_name,
            role=Role(m.role),
            created_at=m.created_at,
        )
        for m, u in rows
    ]


async def add_org_member(
    db: AsyncSession,
    *,
    org_id: UUID,
    email: str,
    role: Role,
    actor_user_id: UUID,
    ip_address: str | None,
) -> OrgMemberSummary:
    normalized = normalize_email(email)
    user = (await db.execute(select(User).where(User.email == normalized))).scalar_one_or_none()
    if user is None:
        raise AppError(
            "User account not found. Ask the user to register first.",
            code="USER_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    existing = (
        await db.execute(
            select(OrgMembership).where(
                OrgMembership.org_id == org_id,
                OrgMembership.user_id == user.id,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise AppError(
            "User is already a member of this organization.",
            code="MEMBER_EXISTS",
            status_code=status.HTTP_409_CONFLICT,
        )

    membership = OrgMembership(org_id=org_id, user_id=user.id, role=role.value)
    db.add(membership)
    await db.flush()

    await record_audit_event(
        db,
        action="org.member_added",
        resource_type="org_membership",
        resource_id=str(membership.id),
        org_id=org_id,
        actor_user_id=actor_user_id,
        ip_address=ip_address,
        details={"target_user_id": str(user.id), "role": role.value},
    )
    await db.commit()

    return OrgMemberSummary(
        membership_id=membership.id,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=role,
        created_at=membership.created_at,
    )


async def _count_org_admins(db: AsyncSession, org_id: UUID) -> int:
    result = await db.execute(
        select(func.count(OrgMembership.id)).where(
            OrgMembership.org_id == org_id,
            OrgMembership.role == Role.ORG_ADMIN.value,
        )
    )
    return int(result.scalar_one())


async def update_member_role(
    db: AsyncSession,
    *,
    org_id: UUID,
    membership_id: UUID,
    new_role: Role,
    actor_user_id: UUID,
    ip_address: str | None,
) -> OrgMemberSummary:
    row = (
        await db.execute(
            select(OrgMembership, User)
            .join(User, User.id == OrgMembership.user_id)
            .where(OrgMembership.id == membership_id, OrgMembership.org_id == org_id)
        )
    ).one_or_none()
    if row is None:
        raise AppError(
            "Organization membership not found.",
            code="MEMBERSHIP_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    membership, user = row
    old_role = Role(membership.role)

    if old_role == Role.ORG_ADMIN and new_role != Role.ORG_ADMIN:
        admin_count = await _count_org_admins(db, org_id)
        if admin_count <= 1:
            raise AppError(
                "Cannot demote the last organization admin.",
                code="LAST_ORG_ADMIN",
                status_code=status.HTTP_409_CONFLICT,
            )

    membership.role = new_role.value
    await db.flush()

    await record_audit_event(
        db,
        action="org.member_role_updated",
        resource_type="org_membership",
        resource_id=str(membership.id),
        org_id=org_id,
        actor_user_id=actor_user_id,
        ip_address=ip_address,
        details={
            "target_user_id": str(user.id),
            "old_role": old_role.value,
            "new_role": new_role.value,
        },
    )
    await db.commit()

    return OrgMemberSummary(
        membership_id=membership.id,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=new_role,
        created_at=membership.created_at,
    )


async def remove_org_member(
    db: AsyncSession,
    *,
    org_id: UUID,
    membership_id: UUID,
    actor_user_id: UUID,
    ip_address: str | None,
) -> None:
    membership = (
        await db.execute(
            select(OrgMembership).where(
                OrgMembership.id == membership_id,
                OrgMembership.org_id == org_id,
            )
        )
    ).scalar_one_or_none()
    if membership is None:
        raise AppError(
            "Organization membership not found.",
            code="MEMBERSHIP_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    if Role(membership.role) == Role.ORG_ADMIN and await _count_org_admins(db, org_id) <= 1:
        raise AppError(
            "Cannot remove the last organization admin.",
            code="LAST_ORG_ADMIN",
            status_code=status.HTTP_409_CONFLICT,
        )

    target_user_id = membership.user_id
    await db.delete(membership)
    await db.flush()

    await record_audit_event(
        db,
        action="org.member_removed",
        resource_type="org_membership",
        resource_id=str(membership_id),
        org_id=org_id,
        actor_user_id=actor_user_id,
        ip_address=ip_address,
        details={"target_user_id": str(target_user_id)},
    )
    await db.commit()


async def create_team(
    db: AsyncSession,
    *,
    org_id: UUID,
    name: str,
    description: str,
    actor_user_id: UUID,
    ip_address: str | None,
) -> TeamSummary:
    existing = (
        await db.execute(select(Team).where(Team.org_id == org_id, Team.name == name.strip()))
    ).scalar_one_or_none()
    if existing is not None:
        raise AppError(
            "A team with this name already exists in the organization.",
            code="TEAM_EXISTS",
            status_code=status.HTTP_409_CONFLICT,
        )

    team = Team(org_id=org_id, name=name.strip(), description=description.strip())
    db.add(team)
    await db.flush()

    await record_audit_event(
        db,
        action="team.created",
        resource_type="team",
        resource_id=str(team.id),
        org_id=org_id,
        actor_user_id=actor_user_id,
        ip_address=ip_address,
        details={"name": team.name},
    )
    await db.commit()

    return TeamSummary(
        id=team.id,
        org_id=team.org_id,
        name=team.name,
        description=team.description,
        member_count=0,
        created_at=team.created_at,
    )


async def list_teams(db: AsyncSession, *, org_id: UUID) -> list[TeamSummary]:
    teams = (
        (
            await db.execute(
                select(Team).where(Team.org_id == org_id).order_by(Team.created_at.asc())
            )
        )
        .scalars()
        .all()
    )
    summaries: list[TeamSummary] = []
    for team in teams:
        count = int(
            (
                await db.execute(
                    select(func.count(TeamMembership.id)).where(TeamMembership.team_id == team.id)
                )
            ).scalar_one()
        )
        summaries.append(
            TeamSummary(
                id=team.id,
                org_id=team.org_id,
                name=team.name,
                description=team.description,
                member_count=count,
                created_at=team.created_at,
            )
        )
    return summaries


async def add_team_member(
    db: AsyncSession,
    *,
    org_id: UUID,
    team_id: UUID,
    membership_id: UUID,
    actor_user_id: UUID,
    ip_address: str | None,
) -> TeamSummary:
    team = (
        await db.execute(select(Team).where(Team.id == team_id, Team.org_id == org_id))
    ).scalar_one_or_none()
    if team is None:
        raise AppError(
            "Team not found.",
            code="TEAM_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    membership = (
        await db.execute(
            select(OrgMembership).where(
                OrgMembership.id == membership_id,
                OrgMembership.org_id == org_id,
            )
        )
    ).scalar_one_or_none()
    if membership is None:
        raise AppError(
            "Organization membership not found in this organization.",
            code="MEMBERSHIP_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    existing = (
        await db.execute(
            select(TeamMembership).where(
                TeamMembership.team_id == team_id,
                TeamMembership.membership_id == membership_id,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise AppError(
            "Member is already assigned to this team.",
            code="TEAM_MEMBER_EXISTS",
            status_code=status.HTTP_409_CONFLICT,
        )

    db.add(TeamMembership(team_id=team_id, membership_id=membership_id))
    await db.flush()

    await record_audit_event(
        db,
        action="team.member_added",
        resource_type="team",
        resource_id=str(team_id),
        org_id=org_id,
        actor_user_id=actor_user_id,
        ip_address=ip_address,
        details={"membership_id": str(membership_id)},
    )
    await db.commit()

    count = int(
        (
            await db.execute(
                select(func.count(TeamMembership.id)).where(TeamMembership.team_id == team_id)
            )
        ).scalar_one()
    )
    return TeamSummary(
        id=team.id,
        org_id=team.org_id,
        name=team.name,
        description=team.description,
        member_count=count,
        created_at=team.created_at,
    )


async def list_org_audit_logs(
    db: AsyncSession,
    *,
    org_id: UUID,
    limit: int = 100,
) -> list[AuditLogEntry]:
    rows = (
        (
            await db.execute(
                select(AuditLog)
                .where(AuditLog.org_id == org_id)
                .order_by(AuditLog.seq.desc())
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )
    return [
        AuditLogEntry(
            id=row.id,
            seq=row.seq,
            org_id=row.org_id,
            actor_user_id=row.actor_user_id,
            action=row.action,
            resource_type=row.resource_type,
            resource_id=row.resource_id,
            outcome=row.outcome,
            ip_address=row.ip_address,
            details=json.loads(row.details_json),
            prev_hash=row.prev_hash,
            entry_hash=row.entry_hash,
            created_at=row.created_at,
        )
        for row in rows
    ]
