"""Integration and security tests for Part 8 GitHub integration."""

from __future__ import annotations

import hashlib
import hmac
import io
import json
import os
import tarfile
from pathlib import Path

import httpx
import pytest
from cryptography.fernet import Fernet
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.core.config import Settings
from app.core.crypto import decrypt_secret
from app.core.exceptions import AppError
from app.main import create_app
from app.models.auth import AuditLog
from app.models.github import GitHubConnection
from app.services.github_client import GitHubClient
from app.utils.safe_archive import extract_repository_tarball

TEST_JWT_SECRET = "test-only-signing-secret-must-be-at-least-32-chars!"
TEST_WEBHOOK_SECRET = "test-webhook-hmac-secret-value"
FAKE_GH_TOKEN = "gho_mock_secret_token_never_expose_1234567890"
STRONG_PASSWORD = "LegacyX!StrongPass2026"


def _make_tarball(files: dict[str, bytes], *, symlink: tuple[str, str] | None = None) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(name=name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
        if symlink is not None:
            link_name, link_target = symlink
            sinfo = tarfile.TarInfo(name=link_name)
            sinfo.type = tarfile.SYMTYPE
            sinfo.linkname = link_target
            tar.addfile(sinfo)
    return buf.getvalue()


def _mock_github_transport() -> httpx.MockTransport:
    tarball_bytes = _make_tarball(
        {
            "acme-legacy-abc1234/README.md": b"# Legacy Banking App\n",
            "acme-legacy-abc1234/src/main.py": b"def fee(x): return x * 0.01\n",
        }
    )

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "github.com" and request.url.path == "/login/oauth/access_token":
            return httpx.Response(
                200, json={"access_token": FAKE_GH_TOKEN, "scope": "read:user,repo"}
            )
        if request.headers.get("Authorization") != f"Bearer {FAKE_GH_TOKEN}":
            return httpx.Response(401, json={"message": "Bad credentials"})

        path = request.url.path
        if path == "/user":
            return httpx.Response(200, json={"id": 42, "login": "acme-bot"})
        if path == "/user/repos":
            return httpx.Response(
                200,
                json=[
                    {
                        "id": 1001,
                        "name": "legacy-banking",
                        "full_name": "acme/legacy-banking",
                        "owner": {"login": "acme"},
                        "default_branch": "main",
                        "private": True,
                        "language": "Python",
                        "description": "Legacy fee calculator",
                        "html_url": "https://github.com/acme/legacy-banking",
                    }
                ],
            )
        if path == "/repos/acme/legacy-banking":
            return httpx.Response(
                200,
                json={
                    "id": 1001,
                    "name": "legacy-banking",
                    "full_name": "acme/legacy-banking",
                    "owner": {"login": "acme"},
                    "default_branch": "main",
                    "private": True,
                    "language": "Python",
                    "description": "Legacy fee calculator",
                    "html_url": "https://github.com/acme/legacy-banking",
                },
            )
        if path == "/repos/acme/legacy-banking/branches":
            return httpx.Response(
                200,
                json=[
                    {"name": "main", "commit": {"sha": "abc1234deadbeef"}, "protected": True},
                    {"name": "develop", "commit": {"sha": "def5678cafebabe"}, "protected": False},
                ],
            )
        if path == "/repos/acme/legacy-banking/commits":
            return httpx.Response(
                200,
                json=[
                    {
                        "sha": "abc1234deadbeef",
                        "commit": {
                            "message": "Initial legacy commit\nDetails",
                            "author": {"name": "Alice", "date": "2026-12-01T10:00:00Z"},
                        },
                        "html_url": "https://github.com/acme/legacy-banking/commit/abc1234deadbeef",
                    }
                ],
            )
        if path.startswith("/repos/acme/legacy-banking/tarball/"):
            return httpx.Response(
                200,
                headers={"Content-Type": "application/x-gzip"},
                content=tarball_bytes,
            )
        return httpx.Response(404, json={"message": "Not Found"})

    return httpx.MockTransport(handler)


@pytest.fixture
async def gh_app(tmp_path: Path):
    fernet_key = Fernet.generate_key().decode("utf-8")
    settings = Settings(
        app_env="test",
        database_url=f"sqlite+aiosqlite:///{(tmp_path / 'gh.db').as_posix()}",
        redis_url=None,
        jwt_secret_key=TEST_JWT_SECRET,
        auth_auto_create_tables=True,
        github_client_id="mock-client-id",
        github_client_secret="mock-client-secret",
        github_token_encryption_key=fernet_key,
        github_webhook_secret=TEST_WEBHOOK_SECRET,
        github_snapshot_storage_dir=str(tmp_path / "snapshots"),
        log_level="WARNING",
        _env_file=None,
    )
    app = create_app(settings)
    app.state.github_client = GitHubClient(settings, transport=_mock_github_transport())
    async with app.router.lifespan_context(app):
        yield app


@pytest.fixture
async def gh_client(gh_app) -> AsyncClient:
    transport = ASGITransport(app=gh_app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


async def _register(client: AsyncClient, email: str, org_name: str) -> dict:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": STRONG_PASSWORD,
            "full_name": "GH Test User",
            "organization_name": org_name,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["data"]


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def test_full_github_flow_encrypts_token_and_never_exposes_it(
    gh_client: AsyncClient, gh_app
) -> None:
    admin = await _register(gh_client, "gh-admin@example.com", "Acme Org")
    org_id = admin["organization"]["id"]
    hdr = _bearer(admin["tokens"]["access_token"])

    # 1. Start OAuth with CSRF state
    auth_start = await gh_client.get("/api/v1/github/authorize", headers=hdr)
    assert auth_start.status_code == 200
    state = auth_start.json()["data"]["state"]
    assert "github.com/login/oauth/authorize" in auth_start.json()["data"]["authorization_url"]

    # 2. Complete OAuth callback
    cb = await gh_client.post(
        "/api/v1/github/callback",
        json={"code": "valid-oauth-code", "state": state},
        headers=hdr,
    )
    assert cb.status_code == 200
    assert cb.json()["data"]["connected"] is True
    assert cb.json()["data"]["github_login"] == "acme-bot"
    assert FAKE_GH_TOKEN not in cb.text

    # Replaying single-use CSRF state must fail
    replay = await gh_client.post(
        "/api/v1/github/callback",
        json={"code": "valid-oauth-code", "state": state},
        headers=hdr,
    )
    assert replay.status_code == 400
    assert replay.json()["error"]["code"] == "INVALID_OAUTH_STATE"

    # Confirm token is encrypted at rest in DB (never plaintext)
    async with gh_app.state.database.session_factory() as db:
        conn = (await db.execute(select(GitHubConnection))).scalar_one()
        assert conn.encrypted_access_token is not None
        assert conn.encrypted_access_token != FAKE_GH_TOKEN
        assert decrypt_secret(gh_app.state.settings, conn.encrypted_access_token) == FAKE_GH_TOKEN
        logs = (await db.execute(select(AuditLog))).scalars().all()
        for entry in logs:
            assert FAKE_GH_TOKEN not in entry.details_json

    # 3. List authorized repos & select one
    repos_resp = await gh_client.get("/api/v1/github/repositories", headers=hdr)
    assert repos_resp.status_code == 200
    assert repos_resp.json()["data"][0]["full_name"] == "acme/legacy-banking"

    sel = await gh_client.post(
        "/api/v1/github/repositories/select",
        json={"owner": "acme", "name": "legacy-banking"},
        headers=hdr,
    )
    assert sel.status_code == 201
    repo_id = sel.json()["data"]["id"]

    # 4. Branches & commits & metadata
    meta = await gh_client.get(f"/api/v1/github/repositories/{repo_id}", headers=hdr)
    assert meta.status_code == 200
    assert meta.json()["data"]["default_branch"] == "main"

    branches = await gh_client.get(f"/api/v1/github/repositories/{repo_id}/branches", headers=hdr)
    assert branches.status_code == 200
    assert len(branches.json()["data"]) == 2

    commits = await gh_client.get(
        f"/api/v1/github/repositories/{repo_id}/commits?branch=main&limit=5", headers=hdr
    )
    assert commits.status_code == 200
    assert commits.json()["data"][0]["sha"] == "abc1234deadbeef"

    # 5. Controlled zero-execution snapshot retrieval & tracked analysis job
    snap = await gh_client.post(
        f"/api/v1/github/repositories/{repo_id}/snapshots",
        json={"branch": "main"},
        headers=hdr,
    )
    assert snap.status_code == 202
    snap_data = snap.json()["data"]
    assert snap_data["snapshot"]["file_count"] == 2
    assert len(snap_data["snapshot"]["content_sha256"]) == 64
    assert snap_data["job"]["status"] == "queued"
    job_id = snap_data["job"]["id"]

    job_get = await gh_client.get(f"/api/v1/github/jobs/{job_id}", headers=hdr)
    assert job_get.status_code == 200
    assert job_get.json()["data"]["id"] == job_id

    # 6. Cross-tenant isolation: second org cannot view first org's repo or job
    other = await _register(gh_client, "other@example.com", "Other Org")
    other_hdr = _bearer(other["tokens"]["access_token"])
    other_repo = await gh_client.get(f"/api/v1/github/repositories/{repo_id}", headers=other_hdr)
    other_job = await gh_client.get(f"/api/v1/github/jobs/{job_id}", headers=other_hdr)
    assert other_repo.status_code == 404
    assert other_job.status_code == 404

    # Viewer role in same org cannot connect or disconnect
    await _register(gh_client, "gh-viewer@example.com", "Viewer Org")
    await gh_client.post(
        f"/api/v1/orgs/{org_id}/members",
        json={"email": "gh-viewer@example.com", "role": "viewer"},
        headers=hdr,
    )
    viewer_login = await gh_client.post(
        "/api/v1/auth/login",
        json={"email": "gh-viewer@example.com", "password": STRONG_PASSWORD, "org_id": org_id},
    )
    viewer_hdr = _bearer(viewer_login.json()["data"]["tokens"]["access_token"])
    assert (await gh_client.get("/api/v1/github/authorize", headers=viewer_hdr)).status_code == 403
    disc_viewer = await gh_client.delete("/api/v1/github/disconnect", headers=viewer_hdr)
    assert disc_viewer.status_code == 403

    # 7. Disconnect securely wipes encrypted token
    disc = await gh_client.delete("/api/v1/github/disconnect", headers=hdr)
    assert disc.status_code == 200
    assert disc.json()["data"]["connected"] is False

    async with gh_app.state.database.session_factory() as db:
        conn = (await db.execute(select(GitHubConnection))).scalar_one()
        assert conn.is_active is False
        assert conn.encrypted_access_token is None

    # Listing repos after disconnect fails cleanly
    assert (await gh_client.get("/api/v1/github/repositories", headers=hdr)).status_code == 404


def test_safe_archive_blocks_zip_slip_and_symlinks(tmp_path: Path) -> None:
    zip_slip = _make_tarball({"../../escape.txt": b"pwned"})
    with pytest.raises(AppError) as exc_info:
        extract_repository_tarball(zip_slip, tmp_path / "slip", max_bytes=10000, max_files=10)
    assert exc_info.value.code == "UNSAFE_ARCHIVE_PATH"

    symlink_tar = _make_tarball(
        {"repo-sha/ok.txt": b"hi"},
        symlink=("repo-sha/badlink", "/etc/passwd"),
    )
    with pytest.raises(AppError) as exc_sym:
        extract_repository_tarball(symlink_tar, tmp_path / "sym", max_bytes=10000, max_files=10)
    assert exc_sym.value.code == "UNSAFE_ARCHIVE_ENTRY"

    too_many = _make_tarball({f"r/f{i}.txt": b"x" for i in range(5)})
    with pytest.raises(AppError) as exc_cnt:
        extract_repository_tarball(too_many, tmp_path / "cnt", max_bytes=10000, max_files=3)
    assert exc_cnt.value.code == "ARCHIVE_FILE_LIMIT"


async def test_webhook_hmac_signature_and_replay_detection(gh_client: AsyncClient) -> None:
    payload = json.dumps({"repository": {"full_name": "acme/legacy-banking"}}).encode("utf-8")
    valid_sig = "sha256=" + hmac.new(
        TEST_WEBHOOK_SECRET.encode("utf-8"), payload, hashlib.sha256
    ).hexdigest()

    # Invalid signature rejected
    bad = await gh_client.post(
        "/api/v1/github/webhooks",
        content=payload,
        headers={
            "Content-Type": "application/json",
            "X-Hub-Signature-256": "sha256=deadbeef",
            "X-GitHub-Delivery": "deliv-1",
            "X-GitHub-Event": "push",
        },
    )
    assert bad.status_code == 401

    # Valid signature accepted once
    ok = await gh_client.post(
        "/api/v1/github/webhooks",
        content=payload,
        headers={
            "Content-Type": "application/json",
            "X-Hub-Signature-256": valid_sig,
            "X-GitHub-Delivery": "deliv-1",
            "X-GitHub-Event": "push",
        },
    )
    assert ok.status_code == 200
    assert ok.json()["data"]["duplicate"] is False

    # Replayed delivery flagged as duplicate
    dup = await gh_client.post(
        "/api/v1/github/webhooks",
        content=payload,
        headers={
            "Content-Type": "application/json",
            "X-Hub-Signature-256": valid_sig,
            "X-GitHub-Delivery": "deliv-1",
            "X-GitHub-Event": "push",
        },
    )
    assert dup.status_code == 200
    assert dup.json()["data"]["duplicate"] is True


@pytest.mark.skipif(
    not (os.getenv("GITHUB_CLIENT_ID") and os.getenv("GITHUB_CLIENT_SECRET")),
    reason="Live GitHub OAuth credentials (GITHUB_CLIENT_ID/SECRET) not configured locally.",
)
async def test_live_github_oauth_configured() -> None:
    assert os.getenv("GITHUB_CLIENT_ID")
