"""GitHub integration REST endpoints under /api/v1/github."""

from __future__ import annotations

import json
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth_deps import AuthContext, get_auth_context, get_client_ip, require_roles
from app.api.dependencies import get_app_settings, get_db_session
from app.core.config import Settings
from app.core.exceptions import AppError
from app.core.logging import request_id_ctx
from app.models.auth import Role
from app.models.github import AnalysisJob, ConnectedRepository
from app.schemas.common import ApiResponse
from app.schemas.github import (
    AnalysisJobResponse,
    BranchSummary,
    CommitSummary,
    ConnectedRepositoryResponse,
    CreateSnapshotRequest,
    GitHubAuthorizeResponse,
    GitHubCallbackRequest,
    GitHubConnectionStatus,
    GitHubRepoMetadata,
    SelectRepositoryRequest,
    SnapshotAndJobResponse,
    WebhookAckResponse,
)
from app.services.github_client import GitHubClient
from app.services.github_service import (
    complete_github_oauth,
    create_snapshot_and_analysis_job,
    disconnect_github,
    fetch_repo_branches,
    fetch_repo_commits,
    get_connection_status,
    get_selected_repo_or_404,
    handle_github_webhook,
    list_authorized_repositories,
    select_repository,
    start_github_oauth,
)
from app.utils.time import utc_now_iso

router = APIRouter(prefix="/github", tags=["GitHub Integration"])

MANAGE_ROLES = (Role.ORG_ADMIN, Role.PROJECT_MANAGER, Role.DEVELOPER)


def get_github_client(
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> GitHubClient:
    override = getattr(request.app.state, "github_client", None)
    if override is not None:
        return override
    return GitHubClient(settings)


@router.get(
    "/authorize",
    response_model=ApiResponse[GitHubAuthorizeResponse],
    summary="Generate GitHub OAuth authorization URL with CSRF state",
)
async def authorize_github(
    ctx: AuthContext = Depends(require_roles(Role.ORG_ADMIN, Role.PROJECT_MANAGER)),
    settings: Settings = Depends(get_app_settings),
    client: GitHubClient = Depends(get_github_client),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[GitHubAuthorizeResponse]:
    data = await start_github_oauth(
        db, settings, client, org_id=ctx.active_org_id, user_id=ctx.user.id
    )
    return ApiResponse[GitHubAuthorizeResponse](
        data=data, request_id=request_id_ctx.get(), timestamp=utc_now_iso()
    )


@router.post(
    "/callback",
    response_model=ApiResponse[GitHubConnectionStatus],
    summary="Complete GitHub OAuth callback and store encrypted token",
)
async def github_callback(
    body: GitHubCallbackRequest,
    ctx: AuthContext = Depends(require_roles(Role.ORG_ADMIN, Role.PROJECT_MANAGER)),
    settings: Settings = Depends(get_app_settings),
    client: GitHubClient = Depends(get_github_client),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[GitHubConnectionStatus]:
    data = await complete_github_oauth(
        db,
        settings,
        client,
        org_id=ctx.active_org_id,
        user_id=ctx.user.id,
        code=body.code,
        raw_state=body.state,
        ip_address=ctx.ip_address,
    )
    return ApiResponse[GitHubConnectionStatus](
        data=data, request_id=request_id_ctx.get(), timestamp=utc_now_iso()
    )


@router.get(
    "/status",
    response_model=ApiResponse[GitHubConnectionStatus],
    summary="Get organization GitHub connection status (never exposes tokens)",
)
async def github_status(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[GitHubConnectionStatus]:
    data = await get_connection_status(db, org_id=ctx.active_org_id)
    return ApiResponse[GitHubConnectionStatus](
        data=data, request_id=request_id_ctx.get(), timestamp=utc_now_iso()
    )


@router.delete(
    "/disconnect",
    response_model=ApiResponse[GitHubConnectionStatus],
    summary="Disconnect GitHub integration and wipe encrypted credential",
)
async def disconnect(
    ctx: AuthContext = Depends(require_roles(Role.ORG_ADMIN)),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[GitHubConnectionStatus]:
    data = await disconnect_github(
        db,
        org_id=ctx.active_org_id,
        actor_user_id=ctx.user.id,
        ip_address=ctx.ip_address,
    )
    return ApiResponse[GitHubConnectionStatus](
        data=data, request_id=request_id_ctx.get(), timestamp=utc_now_iso()
    )


@router.get(
    "/repositories",
    response_model=ApiResponse[list[GitHubRepoMetadata]],
    summary="List authorized repositories from connected GitHub account",
)
async def list_repos(
    ctx: AuthContext = Depends(require_roles(*MANAGE_ROLES, Role.SECURITY_REVIEWER)),
    settings: Settings = Depends(get_app_settings),
    client: GitHubClient = Depends(get_github_client),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[list[GitHubRepoMetadata]]:
    repos = await list_authorized_repositories(db, settings, client, org_id=ctx.active_org_id)
    return ApiResponse[list[GitHubRepoMetadata]](
        data=repos, request_id=request_id_ctx.get(), timestamp=utc_now_iso()
    )


@router.post(
    "/repositories/select",
    response_model=ApiResponse[ConnectedRepositoryResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Select and register a GitHub repository for the active organization",
)
async def select_repo(
    body: SelectRepositoryRequest,
    ctx: AuthContext = Depends(require_roles(*MANAGE_ROLES)),
    settings: Settings = Depends(get_app_settings),
    client: GitHubClient = Depends(get_github_client),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[ConnectedRepositoryResponse]:
    repo = await select_repository(
        db,
        settings,
        client,
        org_id=ctx.active_org_id,
        user_id=ctx.user.id,
        owner=body.owner,
        name=body.name,
        ip_address=ctx.ip_address,
    )
    return ApiResponse[ConnectedRepositoryResponse](
        data=repo, request_id=request_id_ctx.get(), timestamp=utc_now_iso()
    )


@router.get(
    "/repositories/selected",
    response_model=ApiResponse[list[ConnectedRepositoryResponse]],
    summary="List repositories selected by the active organization",
)
async def list_selected_repos(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[list[ConnectedRepositoryResponse]]:
    rows = (
        (
            await db.execute(
                select(ConnectedRepository)
                .where(ConnectedRepository.org_id == ctx.active_org_id)
                .order_by(ConnectedRepository.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    data = [ConnectedRepositoryResponse.model_validate(r) for r in rows]
    return ApiResponse[list[ConnectedRepositoryResponse]](
        data=data, request_id=request_id_ctx.get(), timestamp=utc_now_iso()
    )


@router.get(
    "/repositories/{repo_id}",
    response_model=ApiResponse[ConnectedRepositoryResponse],
    summary="Get stored metadata for a selected repository",
)
async def get_repo(
    repo_id: UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[ConnectedRepositoryResponse]:
    repo = await get_selected_repo_or_404(db, org_id=ctx.active_org_id, repo_id=repo_id)
    return ApiResponse[ConnectedRepositoryResponse](
        data=ConnectedRepositoryResponse.model_validate(repo),
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )


@router.get(
    "/repositories/{repo_id}/branches",
    response_model=ApiResponse[list[BranchSummary]],
    summary="Fetch branches for a selected repository from GitHub",
)
async def get_branches(
    repo_id: UUID,
    ctx: AuthContext = Depends(get_auth_context),
    settings: Settings = Depends(get_app_settings),
    client: GitHubClient = Depends(get_github_client),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[list[BranchSummary]]:
    branches = await fetch_repo_branches(
        db, settings, client, org_id=ctx.active_org_id, repo_id=repo_id
    )
    return ApiResponse[list[BranchSummary]](
        data=branches, request_id=request_id_ctx.get(), timestamp=utc_now_iso()
    )


@router.get(
    "/repositories/{repo_id}/commits",
    response_model=ApiResponse[list[CommitSummary]],
    summary="Fetch recent commits for a selected repository from GitHub",
)
async def get_commits(
    repo_id: UUID,
    branch: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=20, ge=1, le=100),
    ctx: AuthContext = Depends(get_auth_context),
    settings: Settings = Depends(get_app_settings),
    client: GitHubClient = Depends(get_github_client),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[list[CommitSummary]]:
    commits = await fetch_repo_commits(
        db,
        settings,
        client,
        org_id=ctx.active_org_id,
        repo_id=repo_id,
        branch=branch,
        limit=limit,
    )
    return ApiResponse[list[CommitSummary]](
        data=commits, request_id=request_id_ctx.get(), timestamp=utc_now_iso()
    )


@router.post(
    "/repositories/{repo_id}/snapshots",
    response_model=ApiResponse[SnapshotAndJobResponse],
    status_code=status.HTTP_202_ACCEPTED,
    summary="Retrieve pinned source archive safely (no code execution) and queue analysis job",
)
async def create_snapshot(
    repo_id: UUID,
    body: CreateSnapshotRequest,
    ctx: AuthContext = Depends(require_roles(*MANAGE_ROLES)),
    settings: Settings = Depends(get_app_settings),
    client: GitHubClient = Depends(get_github_client),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[SnapshotAndJobResponse]:
    result = await create_snapshot_and_analysis_job(
        db,
        settings,
        client,
        org_id=ctx.active_org_id,
        user_id=ctx.user.id,
        repo_id=repo_id,
        branch=body.branch,
        commit_sha=body.commit_sha,
        ip_address=ctx.ip_address,
    )
    return ApiResponse[SnapshotAndJobResponse](
        data=result, request_id=request_id_ctx.get(), timestamp=utc_now_iso()
    )


@router.get(
    "/jobs",
    response_model=ApiResponse[list[AnalysisJobResponse]],
    summary="List tracked analysis jobs for the active organization",
)
async def list_jobs(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[list[AnalysisJobResponse]]:
    rows = (
        (
            await db.execute(
                select(AnalysisJob)
                .where(AnalysisJob.org_id == ctx.active_org_id)
                .order_by(AnalysisJob.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    data = [AnalysisJobResponse.model_validate(j) for j in rows]
    return ApiResponse[list[AnalysisJobResponse]](
        data=data, request_id=request_id_ctx.get(), timestamp=utc_now_iso()
    )


@router.get(
    "/jobs/{job_id}",
    response_model=ApiResponse[AnalysisJobResponse],
    summary="Get status of a tracked analysis job",
)
async def get_job(
    job_id: UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[AnalysisJobResponse]:
    job = (
        await db.execute(
            select(AnalysisJob).where(
                AnalysisJob.id == job_id,
                AnalysisJob.org_id == ctx.active_org_id,
            )
        )
    ).scalar_one_or_none()
    if job is None:
        raise AppError(
            "Analysis job not found.",
            code="JOB_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    return ApiResponse[AnalysisJobResponse](
        data=AnalysisJobResponse.model_validate(job),
        request_id=request_id_ctx.get(),
        timestamp=utc_now_iso(),
    )


@router.post(
    "/webhooks",
    response_model=ApiResponse[WebhookAckResponse],
    summary="Receive and HMAC-SHA256 verify GitHub webhooks",
)
async def github_webhook(
    request: Request,
    settings: Settings = Depends(get_app_settings),
    db: AsyncSession = Depends(get_db_session),
) -> ApiResponse[WebhookAckResponse]:
    raw_body = await request.body()
    try:
        payload = json.loads(raw_body.decode("utf-8")) if raw_body else {}
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AppError(
            "Invalid JSON webhook payload.",
            code="INVALID_WEBHOOK_PAYLOAD",
            status_code=status.HTTP_400_BAD_REQUEST,
        ) from exc

    ack = await handle_github_webhook(
        db,
        settings,
        raw_body=raw_body,
        signature_header=request.headers.get("x-hub-signature-256"),
        delivery_id=request.headers.get("x-github-delivery"),
        event_type=request.headers.get("x-github-event"),
        payload=payload,
        ip_address=get_client_ip(request),
    )
    return ApiResponse[WebhookAckResponse](
        data=ack, request_id=request_id_ctx.get(), timestamp=utc_now_iso()
    )
