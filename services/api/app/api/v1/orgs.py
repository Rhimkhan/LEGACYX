"""Organization, team, RBAC membership, and audit log endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth_deps import AuthContext, get_auth_context
from app.api.dependencies import get_db_session
from app.core.logging import request_id_ctx
from app.models.auth import Role
from app.schemas.auth import (
    AddMemberRequest,
    AddTeamMemberRequest,
    AuditLogEntry,
    CreateOrgRequest,
    CreateTeamRequest,
    OrgMemberSummary,
    OrgSummary,
    TeamSummary,
    UpdateMemberRoleRequest,
)
from app.schemas.common import ApiResponse
from app.services.auth_service import list_user_organizations
from app.services.org_service import (
    add_org_member,
    add_team_member,
    create_organization,
    create_team,
    get_membership_or_403,
    list_org_audit_logs,
    list_org_members,
    list_teams,
    remove_org_member,
    update_member_role,
)
from app.utils.time import utc_now_iso

router = APIRouter(prefix="/orgs", tags=["Organizations & RBAC"])


@router.get(
    "",
    response_model=ApiResponse[list[OrgSummary]],
    summary="List organizations the current user belongs to",
)
async def get_orgs(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[list[OrgSummary]]:
    orgs = await list_user_organizations(db, user_id=ctx.user.id)
    return ApiResponse[list[OrgSummary]](
        data=orgs,
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )


@router.post(
    "",
    response_model=ApiResponse[OrgSummary],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new organization (creator becomes Organization Admin)",
)
async def post_org(
    body: CreateOrgRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[OrgSummary]:
    org = await create_organization(
        db,
        name=body.name,
        creator_user_id=ctx.user.id,
        ip_address=ctx.ip_address,
    )
    return ApiResponse[OrgSummary](
        data=org,
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )


@router.get(
    "/{org_id}/members",
    response_model=ApiResponse[list[OrgMemberSummary]],
    summary="List members of an organization (any org member)",
)
async def get_members(
    org_id: UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[list[OrgMemberSummary]]:
    await get_membership_or_403(
        db, org_id=org_id, user_id=ctx.user.id, ip_address=ctx.ip_address
    )
    members = await list_org_members(db, org_id=org_id)
    return ApiResponse[list[OrgMemberSummary]](
        data=members,
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )


@router.post(
    "/{org_id}/members",
    response_model=ApiResponse[OrgMemberSummary],
    status_code=status.HTTP_201_CREATED,
    summary="Add an existing user to an organization (Organization Admin only)",
)
async def post_member(
    org_id: UUID,
    body: AddMemberRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[OrgMemberSummary]:
    await get_membership_or_403(
        db,
        org_id=org_id,
        user_id=ctx.user.id,
        allowed_roles={Role.ORG_ADMIN},
        ip_address=ctx.ip_address,
    )
    member = await add_org_member(
        db,
        org_id=org_id,
        email=body.email,
        role=body.role,
        actor_user_id=ctx.user.id,
        ip_address=ctx.ip_address,
    )
    return ApiResponse[OrgMemberSummary](
        data=member,
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )


@router.patch(
    "/{org_id}/members/{membership_id}",
    response_model=ApiResponse[OrgMemberSummary],
    summary="Update a member's RBAC role (Organization Admin only)",
)
async def patch_member_role(
    org_id: UUID,
    membership_id: UUID,
    body: UpdateMemberRoleRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[OrgMemberSummary]:
    await get_membership_or_403(
        db,
        org_id=org_id,
        user_id=ctx.user.id,
        allowed_roles={Role.ORG_ADMIN},
        ip_address=ctx.ip_address,
    )
    member = await update_member_role(
        db,
        org_id=org_id,
        membership_id=membership_id,
        new_role=body.role,
        actor_user_id=ctx.user.id,
        ip_address=ctx.ip_address,
    )
    return ApiResponse[OrgMemberSummary](
        data=member,
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )


@router.delete(
    "/{org_id}/members/{membership_id}",
    response_model=ApiResponse[dict[str, str]],
    summary="Remove a member from an organization (Organization Admin only)",
)
async def delete_member(
    org_id: UUID,
    membership_id: UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[dict[str, str]]:
    await get_membership_or_403(
        db,
        org_id=org_id,
        user_id=ctx.user.id,
        allowed_roles={Role.ORG_ADMIN},
        ip_address=ctx.ip_address,
    )
    await remove_org_member(
        db,
        org_id=org_id,
        membership_id=membership_id,
        actor_user_id=ctx.user.id,
        ip_address=ctx.ip_address,
    )
    return ApiResponse[dict[str, str]](
        data={"status": "removed", "membership_id": str(membership_id)},
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )


@router.get(
    "/{org_id}/teams",
    response_model=ApiResponse[list[TeamSummary]],
    summary="List teams in an organization (any org member)",
)
async def get_teams(
    org_id: UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[list[TeamSummary]]:
    await get_membership_or_403(
        db, org_id=org_id, user_id=ctx.user.id, ip_address=ctx.ip_address
    )
    teams = await list_teams(db, org_id=org_id)
    return ApiResponse[list[TeamSummary]](
        data=teams,
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )


@router.post(
    "/{org_id}/teams",
    response_model=ApiResponse[TeamSummary],
    status_code=status.HTTP_201_CREATED,
    summary="Create a team (Organization Admin or Project Manager)",
)
async def post_team(
    org_id: UUID,
    body: CreateTeamRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[TeamSummary]:
    await get_membership_or_403(
        db,
        org_id=org_id,
        user_id=ctx.user.id,
        allowed_roles={Role.ORG_ADMIN, Role.PROJECT_MANAGER},
        ip_address=ctx.ip_address,
    )
    team = await create_team(
        db,
        org_id=org_id,
        name=body.name,
        description=body.description,
        actor_user_id=ctx.user.id,
        ip_address=ctx.ip_address,
    )
    return ApiResponse[TeamSummary](
        data=team,
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )


@router.post(
    "/{org_id}/teams/{team_id}/members",
    response_model=ApiResponse[TeamSummary],
    status_code=status.HTTP_201_CREATED,
    summary="Assign an organization member to a team (Admin or Project Manager)",
)
async def post_team_member(
    org_id: UUID,
    team_id: UUID,
    body: AddTeamMemberRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[TeamSummary]:
    await get_membership_or_403(
        db,
        org_id=org_id,
        user_id=ctx.user.id,
        allowed_roles={Role.ORG_ADMIN, Role.PROJECT_MANAGER},
        ip_address=ctx.ip_address,
    )
    team = await add_team_member(
        db,
        org_id=org_id,
        team_id=team_id,
        membership_id=body.membership_id,
        actor_user_id=ctx.user.id,
        ip_address=ctx.ip_address,
    )
    return ApiResponse[TeamSummary](
        data=team,
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )


@router.get(
    "/{org_id}/audit-logs",
    response_model=ApiResponse[list[AuditLogEntry]],
    summary="Read organization audit logs (Organization Admin or Security Reviewer)",
)
async def get_audit_logs(
    org_id: UUID,
    limit: int = Query(default=100, ge=1, le=500),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[list[AuditLogEntry]]:
    await get_membership_or_403(
        db,
        org_id=org_id,
        user_id=ctx.user.id,
        allowed_roles={Role.ORG_ADMIN, Role.SECURITY_REVIEWER},
        ip_address=ctx.ip_address,
    )
    entries = await list_org_audit_logs(db, org_id=org_id, limit=limit)
    return ApiResponse[list[AuditLogEntry]](
        data=entries,
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )
