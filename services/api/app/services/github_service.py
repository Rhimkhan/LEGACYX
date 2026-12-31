"""Business logic for secure GitHub OAuth, repo browsing, snapshots, jobs, and webhooks."""

from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID

from fastapi import status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.crypto import (
    decrypt_secret,
    encrypt_secret,
    verify_github_webhook_signature,
)
from app.core.exceptions import AppError
from app.core.security import ensure_utc, hash_opaque_token
from app.models.github import (
    AnalysisJob,
    ConnectedRepository,
    GitHubConnection,
    GitHubOAuthState,
    RepositorySnapshot,
    WebhookDelivery,
)
from app.schemas.github import (
    AnalysisJobResponse,
    BranchSummary,
    CommitSummary,
    ConnectedRepositoryResponse,
    GitHubAuthorizeResponse,
    GitHubConnectionStatus,
    GitHubRepoMetadata,
    SnapshotAndJobResponse,
    SnapshotResponse,
    WebhookAckResponse,
)
from app.services.audit_service import record_audit_event
from app.services.github_client import GitHubClient
from app.utils.safe_archive import extract_repository_tarball


def _map_repo_metadata(raw: dict) -> GitHubRepoMetadata:
    owner_obj = raw.get("owner") or {}
    return GitHubRepoMetadata(
        github_repo_id=int(raw["id"]),
        owner=str(owner_obj.get("login", "")),
        name=str(raw["name"]),
        full_name=str(raw["full_name"]),
        default_branch=str(raw.get("default_branch") or "main"),
        is_private=bool(raw.get("private", True)),
        primary_language=raw.get("language"),
        description=raw.get("description"),
        html_url=str(raw["html_url"]),
    )


async def start_github_oauth(
    db: AsyncSession,
    settings: Settings,
    client: GitHubClient,
    *,
    org_id: UUID,
    user_id: UUID,
) -> GitHubAuthorizeResponse:
    raw_state = secrets.token_urlsafe(32)
    now = datetime.now(UTC)
    expires = now + timedelta(minutes=settings.github_oauth_state_ttl_minutes)
    auth_url = client.build_authorize_url(state=raw_state)

    db.add(
        GitHubOAuthState(
            org_id=org_id,
            user_id=user_id,
            state_hash=hash_opaque_token(raw_state),
            created_at=now,
            expires_at=expires,
        )
    )
    await db.commit()

    return GitHubAuthorizeResponse(
        authorization_url=auth_url,
        state=raw_state,
        expires_at=expires,
        scopes=settings.github_oauth_scopes,
    )


async def complete_github_oauth(
    db: AsyncSession,
    settings: Settings,
    client: GitHubClient,
    *,
    org_id: UUID,
    user_id: UUID,
    code: str,
    raw_state: str,
    ip_address: str | None,
) -> GitHubConnectionStatus:
    state_hash = hash_opaque_token(raw_state)
    state_row = (
        await db.execute(
            select(GitHubOAuthState).where(
                GitHubOAuthState.state_hash == state_hash,
                GitHubOAuthState.org_id == org_id,
                GitHubOAuthState.user_id == user_id,
            )
        )
    ).scalar_one_or_none()

    now = datetime.now(UTC)
    if (
        state_row is None
        or state_row.used_at is not None
        or ensure_utc(state_row.expires_at) <= now
    ):
        raise AppError(
            "Invalid or expired OAuth state parameter.",
            code="INVALID_OAUTH_STATE",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    state_row.used_at = now
    await db.flush()

    access_token, scope = await client.exchange_code_for_token(code=code)
    gh_user = await client.get_authenticated_user(access_token=access_token)
    encrypted = encrypt_secret(settings, access_token)

    conn = (
        await db.execute(select(GitHubConnection).where(GitHubConnection.org_id == org_id))
    ).scalar_one_or_none()
    if conn is None:
        conn = GitHubConnection(
            org_id=org_id,
            connected_by_user_id=user_id,
            github_user_id=int(gh_user["id"]),
            github_login=str(gh_user["login"]),
            scopes=scope or settings.github_oauth_scopes,
            encrypted_access_token=encrypted,
            is_active=True,
            disconnected_at=None,
        )
        db.add(conn)
    else:
        conn.connected_by_user_id = user_id
        conn.github_user_id = int(gh_user["id"])
        conn.github_login = str(gh_user["login"])
        conn.scopes = scope or settings.github_oauth_scopes
        conn.encrypted_access_token = encrypted
        conn.is_active = True
        conn.disconnected_at = None

    await db.flush()
    await record_audit_event(
        db,
        action="github.connected",
        resource_type="github_connection",
        resource_id=str(conn.id),
        org_id=org_id,
        actor_user_id=user_id,
        ip_address=ip_address,
        details={"github_login": conn.github_login, "scopes": conn.scopes},
    )
    await db.commit()

    return GitHubConnectionStatus(
        connected=True,
        github_login=conn.github_login,
        github_user_id=conn.github_user_id,
        scopes=conn.scopes,
        connected_at=conn.updated_at,
    )


async def get_active_connection_and_token(
    db: AsyncSession,
    settings: Settings,
    *,
    org_id: UUID,
) -> tuple[GitHubConnection, str]:
    conn = (
        await db.execute(
            select(GitHubConnection).where(
                GitHubConnection.org_id == org_id,
                GitHubConnection.is_active.is_(True),
            )
        )
    ).scalar_one_or_none()
    if conn is None or not conn.encrypted_access_token:
        raise AppError(
            "No active GitHub connection for this organization.",
            code="GITHUB_NOT_CONNECTED",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    return conn, decrypt_secret(settings, conn.encrypted_access_token)


async def get_connection_status(
    db: AsyncSession,
    *,
    org_id: UUID,
) -> GitHubConnectionStatus:
    conn = (
        await db.execute(select(GitHubConnection).where(GitHubConnection.org_id == org_id))
    ).scalar_one_or_none()
    if conn is None:
        return GitHubConnectionStatus(connected=False)
    return GitHubConnectionStatus(
        connected=conn.is_active and bool(conn.encrypted_access_token),
        github_login=conn.github_login,
        github_user_id=conn.github_user_id,
        scopes=conn.scopes if conn.is_active else None,
        connected_at=conn.updated_at if conn.is_active else None,
        disconnected_at=conn.disconnected_at,
    )


async def disconnect_github(
    db: AsyncSession,
    *,
    org_id: UUID,
    actor_user_id: UUID,
    ip_address: str | None,
) -> GitHubConnectionStatus:
    conn = (
        await db.execute(select(GitHubConnection).where(GitHubConnection.org_id == org_id))
    ).scalar_one_or_none()
    if conn is None:
        raise AppError(
            "No GitHub integration found for this organization.",
            code="GITHUB_NOT_CONNECTED",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    now = datetime.now(UTC)
    conn.encrypted_access_token = None
    conn.is_active = False
    conn.disconnected_at = now
    await db.flush()

    await record_audit_event(
        db,
        action="github.disconnected",
        resource_type="github_connection",
        resource_id=str(conn.id),
        org_id=org_id,
        actor_user_id=actor_user_id,
        ip_address=ip_address,
        details={"github_login": conn.github_login},
    )
    await db.commit()

    return GitHubConnectionStatus(
        connected=False,
        github_login=conn.github_login,
        github_user_id=conn.github_user_id,
        disconnected_at=now,
    )


async def list_authorized_repositories(
    db: AsyncSession,
    settings: Settings,
    client: GitHubClient,
    *,
    org_id: UUID,
) -> list[GitHubRepoMetadata]:
    _, token = await get_active_connection_and_token(db, settings, org_id=org_id)
    repos = await client.list_repositories(access_token=token)
    return [_map_repo_metadata(item) for item in repos]


async def select_repository(
    db: AsyncSession,
    settings: Settings,
    client: GitHubClient,
    *,
    org_id: UUID,
    user_id: UUID,
    owner: str,
    name: str,
    ip_address: str | None,
) -> ConnectedRepositoryResponse:
    conn, token = await get_active_connection_and_token(db, settings, org_id=org_id)
    raw_repo = await client.get_repository(access_token=token, owner=owner, name=name)
    meta = _map_repo_metadata(raw_repo)

    existing = (
        await db.execute(
            select(ConnectedRepository).where(
                ConnectedRepository.org_id == org_id,
                ConnectedRepository.github_repo_id == meta.github_repo_id,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        existing.default_branch = meta.default_branch
        existing.primary_language = meta.primary_language
        existing.description = meta.description
        existing.is_private = meta.is_private
        repo = existing
    else:
        repo = ConnectedRepository(
            org_id=org_id,
            connection_id=conn.id,
            selected_by_user_id=user_id,
            github_repo_id=meta.github_repo_id,
            owner=meta.owner,
            name=meta.name,
            full_name=meta.full_name,
            default_branch=meta.default_branch,
            is_private=meta.is_private,
            primary_language=meta.primary_language,
            description=meta.description,
            html_url=meta.html_url,
        )
        db.add(repo)
    await db.flush()

    await record_audit_event(
        db,
        action="github.repo_selected",
        resource_type="connected_repository",
        resource_id=str(repo.id),
        org_id=org_id,
        actor_user_id=user_id,
        ip_address=ip_address,
        details={"full_name": repo.full_name, "is_private": repo.is_private},
    )
    await db.commit()
    await db.refresh(repo)
    return ConnectedRepositoryResponse.model_validate(repo)


async def get_selected_repo_or_404(
    db: AsyncSession,
    *,
    org_id: UUID,
    repo_id: UUID,
) -> ConnectedRepository:
    repo = (
        await db.execute(
            select(ConnectedRepository).where(
                ConnectedRepository.id == repo_id,
                ConnectedRepository.org_id == org_id,
            )
        )
    ).scalar_one_or_none()
    if repo is None:
        raise AppError(
            "Connected repository not found in this organization.",
            code="REPO_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    return repo


async def fetch_repo_branches(
    db: AsyncSession,
    settings: Settings,
    client: GitHubClient,
    *,
    org_id: UUID,
    repo_id: UUID,
) -> list[BranchSummary]:
    repo = await get_selected_repo_or_404(db, org_id=org_id, repo_id=repo_id)
    _, token = await get_active_connection_and_token(db, settings, org_id=org_id)
    raw_branches = await client.list_branches(
        access_token=token, owner=repo.owner, name=repo.name
    )
    return [
        BranchSummary(
            name=str(item["name"]),
            commit_sha=str((item.get("commit") or {}).get("sha", "")),
            protected=bool(item.get("protected", False)),
        )
        for item in raw_branches
    ]


async def fetch_repo_commits(
    db: AsyncSession,
    settings: Settings,
    client: GitHubClient,
    *,
    org_id: UUID,
    repo_id: UUID,
    branch: str | None = None,
    limit: int = 20,
) -> list[CommitSummary]:
    repo = await get_selected_repo_or_404(db, org_id=org_id, repo_id=repo_id)
    _, token = await get_active_connection_and_token(db, settings, org_id=org_id)
    raw_commits = await client.list_commits(
        access_token=token,
        owner=repo.owner,
        name=repo.name,
        sha=branch or repo.default_branch,
        per_page=limit,
    )
    summaries: list[CommitSummary] = []
    for item in raw_commits:
        commit_obj = item.get("commit") or {}
        author_obj = commit_obj.get("author") or {}
        summaries.append(
            CommitSummary(
                sha=str(item["sha"]),
                message=str(commit_obj.get("message", "")).splitlines()[0][:240],
                author_name=str(author_obj.get("name", "unknown")),
                authored_at=author_obj.get("date"),
                html_url=item.get("html_url"),
            )
        )
    return summaries


async def create_snapshot_and_analysis_job(
    db: AsyncSession,
    settings: Settings,
    client: GitHubClient,
    *,
    org_id: UUID,
    user_id: UUID,
    repo_id: UUID,
    branch: str | None,
    commit_sha: str | None,
    ip_address: str | None,
) -> SnapshotAndJobResponse:
    """Download pinned-commit source safely without executing any repository code."""
    repo = await get_selected_repo_or_404(db, org_id=org_id, repo_id=repo_id)
    _, token = await get_active_connection_and_token(db, settings, org_id=org_id)

    target_branch = branch or repo.default_branch
    resolved_sha = commit_sha
    if not resolved_sha:
        commits = await client.list_commits(
            access_token=token,
            owner=repo.owner,
            name=repo.name,
            sha=target_branch,
            per_page=1,
        )
        if not commits:
            raise AppError(
                "No commits found for the requested branch.",
                code="BRANCH_EMPTY",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        resolved_sha = str(commits[0]["sha"])

    tarball = await client.download_tarball(
        access_token=token,
        owner=repo.owner,
        name=repo.name,
        ref=resolved_sha,
        max_bytes=settings.github_max_archive_bytes,
    )

    dest_dir = (
        Path(settings.github_snapshot_storage_dir)
        / str(org_id)
        / str(repo.id)
        / resolved_sha[:16]
    )
    manifest = extract_repository_tarball(
        tarball,
        dest_dir,
        max_bytes=settings.github_max_archive_bytes,
        max_files=settings.github_max_archive_files,
    )

    snapshot = RepositorySnapshot(
        org_id=org_id,
        repository_id=repo.id,
        branch=target_branch,
        commit_sha=resolved_sha,
        storage_path=str(dest_dir),
        file_count=manifest.file_count,
        total_bytes=manifest.total_bytes,
        content_sha256=manifest.content_sha256,
        created_by_user_id=user_id,
    )
    db.add(snapshot)
    await db.flush()

    job = AnalysisJob(
        org_id=org_id,
        repository_id=repo.id,
        snapshot_id=snapshot.id,
        triggered_by_user_id=user_id,
        status="queued",
        stage="awaiting_worker",
    )
    db.add(job)
    await db.flush()

    await record_audit_event(
        db,
        action="github.snapshot_created",
        resource_type="repository_snapshot",
        resource_id=str(snapshot.id),
        org_id=org_id,
        actor_user_id=user_id,
        ip_address=ip_address,
        details={
            "repository": repo.full_name,
            "commit_sha": resolved_sha,
            "file_count": manifest.file_count,
            "job_id": str(job.id),
        },
    )
    await db.commit()
    await db.refresh(snapshot)
    await db.refresh(job)

    return SnapshotAndJobResponse(
        snapshot=SnapshotResponse.model_validate(snapshot),
        job=AnalysisJobResponse.model_validate(job),
    )


async def handle_github_webhook(
    db: AsyncSession,
    settings: Settings,
    *,
    raw_body: bytes,
    signature_header: str | None,
    delivery_id: str | None,
    event_type: str | None,
    payload: dict,
    ip_address: str | None,
) -> WebhookAckResponse:
    if not verify_github_webhook_signature(
        settings.github_webhook_secret, raw_body, signature_header
    ):
        await record_audit_event(
            db,
            action="github.webhook_rejected",
            resource_type="webhook",
            outcome="denied",
            ip_address=ip_address,
            details={"reason": "invalid_signature", "event_type": event_type or "unknown"},
        )
        await db.commit()
        raise AppError(
            "Invalid GitHub webhook signature.",
            code="INVALID_WEBHOOK_SIGNATURE",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    safe_delivery = (delivery_id or "").strip()
    safe_event = (event_type or "unknown").strip()[:80]
    if not safe_delivery:
        raise AppError(
            "Missing X-GitHub-Delivery header.",
            code="MISSING_DELIVERY_ID",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    existing = (
        await db.execute(
            select(WebhookDelivery).where(WebhookDelivery.delivery_id == safe_delivery)
        )
    ).scalar_one_or_none()
    if existing is not None:
        return WebhookAckResponse(
            accepted=True,
            duplicate=True,
            event_type=safe_event,
            delivery_id=safe_delivery,
        )

    repo_full_name = (payload.get("repository") or {}).get("full_name")
    db.add(
        WebhookDelivery(
            delivery_id=safe_delivery,
            event_type=safe_event,
            repository_full_name=str(repo_full_name) if repo_full_name else None,
        )
    )
    await record_audit_event(
        db,
        action="github.webhook_received",
        resource_type="webhook",
        resource_id=safe_delivery,
        ip_address=ip_address,
        details={"event_type": safe_event, "repository": repo_full_name},
    )
    await db.commit()

    return WebhookAckResponse(
        accepted=True,
        duplicate=False,
        event_type=safe_event,
        delivery_id=safe_delivery,
    )
