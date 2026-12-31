"""Pydantic schemas for GitHub integration (no token fields ever exposed)."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class GitHubAuthorizeResponse(BaseModel):
    authorization_url: str
    state: str
    expires_at: datetime
    scopes: str


class GitHubCallbackRequest(BaseModel):
    code: str = Field(min_length=4, max_length=512)
    state: str = Field(min_length=16, max_length=256)


class GitHubConnectionStatus(BaseModel):
    connected: bool
    github_login: str | None = None
    github_user_id: int | None = None
    scopes: str | None = None
    connected_at: datetime | None = None
    disconnected_at: datetime | None = None


class GitHubRepoMetadata(BaseModel):
    github_repo_id: int
    owner: str
    name: str
    full_name: str
    default_branch: str
    is_private: bool
    primary_language: str | None = None
    description: str | None = None
    html_url: str


class SelectRepositoryRequest(BaseModel):
    owner: str = Field(min_length=1, max_length=120, pattern=r"^[A-Za-z0-9_.-]+$")
    name: str = Field(min_length=1, max_length=160, pattern=r"^[A-Za-z0-9_.-]+$")


class ConnectedRepositoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    org_id: UUID
    github_repo_id: int
    owner: str
    name: str
    full_name: str
    default_branch: str
    is_private: bool
    primary_language: str | None
    description: str | None
    html_url: str
    created_at: datetime


class BranchSummary(BaseModel):
    name: str
    commit_sha: str
    protected: bool = False


class CommitSummary(BaseModel):
    sha: str
    message: str
    author_name: str
    authored_at: str | None = None
    html_url: str | None = None


class CreateSnapshotRequest(BaseModel):
    branch: str | None = Field(default=None, min_length=1, max_length=120)
    commit_sha: str | None = Field(default=None, min_length=7, max_length=64)


class SnapshotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    repository_id: UUID
    branch: str
    commit_sha: str
    file_count: int
    total_bytes: int
    content_sha256: str
    created_at: datetime


class AnalysisJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    repository_id: UUID
    snapshot_id: UUID
    status: str
    stage: str
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class SnapshotAndJobResponse(BaseModel):
    snapshot: SnapshotResponse
    job: AnalysisJobResponse


class WebhookAckResponse(BaseModel):
    accepted: bool
    duplicate: bool = False
    event_type: str
    delivery_id: str
