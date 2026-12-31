"""Pydantic schemas for authentication, RBAC, organizations, teams, sessions, and audit logs."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.auth import Role


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    full_name: str = Field(min_length=1, max_length=160)
    organization_name: str | None = Field(default=None, min_length=2, max_length=120)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    org_id: UUID | None = None


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=20, max_length=512)


class LogoutRequest(BaseModel):
    refresh_token: str | None = Field(default=None, max_length=512)


class ProfileUpdateRequest(BaseModel):
    full_name: str = Field(min_length=1, max_length=160)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)


class UserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    full_name: str
    is_active: bool
    created_at: datetime


class OrgSummary(BaseModel):
    id: UUID
    name: str
    slug: str
    role: Role
    created_at: datetime


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"  # noqa: S105
    expires_in: int
    session_id: UUID
    active_org_id: UUID
    active_role: Role


class AuthResponse(BaseModel):
    user: UserSummary
    organization: OrgSummary
    tokens: TokenPair


class UserProfileResponse(BaseModel):
    user: UserSummary
    active_org_id: UUID
    active_role: Role
    session_id: UUID
    organizations: list[OrgSummary]


class SessionSummary(BaseModel):
    id: UUID
    org_id: UUID
    ip_address: str | None
    user_agent: str | None
    created_at: datetime
    last_used_at: datetime
    expires_at: datetime
    revoked_at: datetime | None
    is_current: bool


class CreateOrgRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)


class AddMemberRequest(BaseModel):
    email: EmailStr
    role: Role


class UpdateMemberRoleRequest(BaseModel):
    role: Role


class OrgMemberSummary(BaseModel):
    membership_id: UUID
    user_id: UUID
    email: str
    full_name: str
    role: Role
    created_at: datetime


class CreateTeamRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=400)


class AddTeamMemberRequest(BaseModel):
    membership_id: UUID


class TeamSummary(BaseModel):
    id: UUID
    org_id: UUID
    name: str
    description: str
    member_count: int
    created_at: datetime


class AuditLogEntry(BaseModel):
    id: UUID
    seq: int
    org_id: UUID | None
    actor_user_id: UUID | None
    action: str
    resource_type: str
    resource_id: str | None
    outcome: str
    ip_address: str | None
    details: dict[str, Any]
    prev_hash: str
    entry_hash: str
    created_at: datetime
