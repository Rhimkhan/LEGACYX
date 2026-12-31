"""Comprehensive automated authentication, RBAC, session, token-rotation, and audit tests."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import jwt
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.core.config import Settings
from app.core.security import verify_password
from app.main import create_app
from app.models.auth import AuditLog, RefreshToken, Role, User
from app.services.audit_service import verify_audit_chain

TEST_JWT_SECRET = "test-only-signing-secret-must-be-at-least-32-chars!"
STRONG_PASSWORD = "LegacyX!StrongPass2026"
ALT_PASSWORD = "LegacyX!NewStrongPass2027"


@pytest.fixture
async def auth_app(tmp_path: Path):
    db_file = tmp_path / "auth_test.db"
    settings = Settings(
        app_env="test",
        database_url=f"sqlite+aiosqlite:///{db_file.as_posix()}",
        redis_url=None,
        jwt_secret_key=TEST_JWT_SECRET,
        jwt_access_token_expire_minutes=15,
        jwt_refresh_token_expire_days=7,
        auth_auto_create_tables=True,
        log_level="WARNING",
        _env_file=None,
    )
    app = create_app(settings)
    async with app.router.lifespan_context(app):
        yield app


@pytest.fixture
async def auth_client(auth_app) -> AsyncClient:
    transport = ASGITransport(app=auth_app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


async def _register(
    client: AsyncClient,
    *,
    email: str,
    full_name: str = "Test User",
    password: str = STRONG_PASSWORD,
    org_name: str | None = "Acme Modernization",
) -> dict:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": full_name,
            "organization_name": org_name,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["data"]


def _bearer(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


async def test_register_hashes_password_with_argon2id_and_never_stores_plaintext(
    auth_client: AsyncClient, auth_app
) -> None:
    data = await _register(auth_client, email="Alice@Example.com", full_name="Alice Admin")
    assert data["user"]["email"] == "alice@example.com"
    assert data["organization"]["role"] == Role.ORG_ADMIN.value
    assert "password" not in data["user"]
    assert "password_hash" not in data["user"]

    # Inspect stored DB row directly
    async with auth_app.state.database.session_factory() as db:
        user = (
            await db.execute(select(User).where(User.email == "alice@example.com"))
        ).scalar_one()
        assert user.password_hash != STRONG_PASSWORD
        assert user.password_hash.startswith("$argon2id$")
        assert verify_password(STRONG_PASSWORD, user.password_hash) is True
        assert verify_password("WrongPassword123!", user.password_hash) is False

        # Refresh token is also stored only as SHA-256 hash
        raw_refresh = data["tokens"]["refresh_token"]
        rt = (await db.execute(select(RefreshToken))).scalar_one()
        assert rt.token_hash != raw_refresh
        assert len(rt.token_hash) == 64


async def test_duplicate_email_and_weak_password_rejected(auth_client: AsyncClient) -> None:
    await _register(auth_client, email="dup@example.com")
    dup = await auth_client.post(
        "/api/v1/auth/register",
        json={"email": "DUP@example.com", "password": STRONG_PASSWORD, "full_name": "Dup"},
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "EMAIL_ALREADY_EXISTS"

    weak = await auth_client.post(
        "/api/v1/auth/register",
        json={"email": "weak@example.com", "password": "alllowercasepassword", "full_name": "W"},
    )
    assert weak.status_code == 400
    assert weak.json()["error"]["code"] == "WEAK_PASSWORD"


async def test_login_logout_and_revoked_access_token_rejected(auth_client: AsyncClient) -> None:
    await _register(auth_client, email="login@example.com")

    bad = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": "login@example.com", "password": "IncorrectPassword1!"},
    )
    assert bad.status_code == 401

    good = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": "login@example.com", "password": STRONG_PASSWORD},
    )
    assert good.status_code == 200
    access = good.json()["data"]["tokens"]["access_token"]

    me = await auth_client.get("/api/v1/auth/me", headers=_bearer(access))
    assert me.status_code == 200
    assert me.json()["data"]["user"]["email"] == "login@example.com"

    logout = await auth_client.post("/api/v1/auth/logout", headers=_bearer(access))
    assert logout.status_code == 200

    # Immediate server-side revocation invalidates the still-unexpired access JWT
    after = await auth_client.get("/api/v1/auth/me", headers=_bearer(access))
    assert after.status_code == 401
    assert after.json()["error"]["code"] == "SESSION_REVOKED"


async def test_expired_access_token_rejected(auth_client: AsyncClient, auth_app) -> None:
    data = await _register(auth_client, email="exp@example.com")
    now = datetime.now(UTC)
    expired = jwt.encode(
        {
            "sub": data["user"]["id"],
            "sid": data["tokens"]["session_id"],
            "org_id": data["organization"]["id"],
            "role": Role.ORG_ADMIN.value,
            "typ": "access",
            "jti": "expired-jti",
            "iss": auth_app.state.settings.jwt_issuer,
            "aud": auth_app.state.settings.jwt_audience,
            "iat": int((now - timedelta(minutes=30)).timestamp()),
            "exp": int((now - timedelta(minutes=1)).timestamp()),
        },
        TEST_JWT_SECRET,
        algorithm="HS256",
    )
    resp = await auth_client.get("/api/v1/auth/me", headers=_bearer(expired))
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "TOKEN_EXPIRED"


async def test_refresh_token_rotation_and_reuse_detection(auth_client: AsyncClient) -> None:
    data = await _register(auth_client, email="rotate@example.com")
    rt1 = data["tokens"]["refresh_token"]

    # First rotation succeeds and returns a brand new refresh token
    r1 = await auth_client.post("/api/v1/auth/refresh", json={"refresh_token": rt1})
    assert r1.status_code == 200
    rt2 = r1.json()["data"]["refresh_token"]
    access2 = r1.json()["data"]["access_token"]
    assert rt2 != rt1

    # Replaying rt1 triggers reuse detection and revokes the ENTIRE session + rt2
    replay = await auth_client.post("/api/v1/auth/refresh", json={"refresh_token": rt1})
    assert replay.status_code == 401
    assert replay.json()["error"]["code"] == "REFRESH_TOKEN_REUSE"

    # rt2 and access2 must now both be invalid
    after_rt2 = await auth_client.post("/api/v1/auth/refresh", json={"refresh_token": rt2})
    assert after_rt2.status_code == 401
    after_access2 = await auth_client.get("/api/v1/auth/me", headers=_bearer(access2))
    assert after_access2.status_code == 401


async def test_profile_update_password_change_and_session_management(
    auth_client: AsyncClient,
) -> None:
    reg = await _register(auth_client, email="sess@example.com", full_name="Original Name")
    access1 = reg["tokens"]["access_token"]

    login2 = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": "sess@example.com", "password": STRONG_PASSWORD},
    )
    access2 = login2.json()["data"]["tokens"]["access_token"]
    session2_id = login2.json()["data"]["tokens"]["session_id"]

    # Profile update
    upd = await auth_client.patch(
        "/api/v1/auth/me", json={"full_name": "Updated Name"}, headers=_bearer(access1)
    )
    assert upd.status_code == 200
    assert upd.json()["data"]["full_name"] == "Updated Name"

    # List both sessions
    sessions = await auth_client.get("/api/v1/auth/sessions", headers=_bearer(access1))
    assert sessions.status_code == 200
    assert len(sessions.json()["data"]) == 2

    # Change password revokes session 2 while keeping current session 1 alive
    chg = await auth_client.post(
        "/api/v1/auth/change-password",
        json={"current_password": STRONG_PASSWORD, "new_password": ALT_PASSWORD},
        headers=_bearer(access1),
    )
    assert chg.status_code == 200
    assert chg.json()["data"]["other_sessions_revoked"] == 1

    assert (await auth_client.get("/api/v1/auth/me", headers=_bearer(access1))).status_code == 200
    assert (await auth_client.get("/api/v1/auth/me", headers=_bearer(access2))).status_code == 401

    # Revoking own remaining session works
    rev = await auth_client.delete(
        f"/api/v1/auth/sessions/{reg['tokens']['session_id']}", headers=_bearer(access1)
    )
    assert rev.status_code == 200
    assert session2_id != reg["tokens"]["session_id"]
    assert (await auth_client.get("/api/v1/auth/me", headers=_bearer(access1))).status_code == 401


async def test_rbac_all_five_roles_teams_and_audit_chain(
    auth_client: AsyncClient, auth_app
) -> None:
    admin = await _register(auth_client, email="admin@example.com", org_name="Enterprise Org")
    org_id = admin["organization"]["id"]
    admin_tok = admin["tokens"]["access_token"]

    pm = await _register(auth_client, email="pm@example.com", org_name="PM Personal")
    dev = await _register(auth_client, email="dev@example.com", org_name="Dev Personal")
    sec = await _register(auth_client, email="sec@example.com", org_name="Sec Personal")
    viewer = await _register(auth_client, email="viewer@example.com", org_name="Viewer Personal")

    # Admin adds each user with the 5 enterprise RBAC roles
    pm_m = await auth_client.post(
        f"/api/v1/orgs/{org_id}/members",
        json={"email": "pm@example.com", "role": "project_manager"},
        headers=_bearer(admin_tok),
    )
    dev_m = await auth_client.post(
        f"/api/v1/orgs/{org_id}/members",
        json={"email": "dev@example.com", "role": "developer"},
        headers=_bearer(admin_tok),
    )
    sec_m = await auth_client.post(
        f"/api/v1/orgs/{org_id}/members",
        json={"email": "sec@example.com", "role": "security_reviewer"},
        headers=_bearer(admin_tok),
    )
    view_m = await auth_client.post(
        f"/api/v1/orgs/{org_id}/members",
        json={"email": "viewer@example.com", "role": "viewer"},
        headers=_bearer(admin_tok),
    )
    assert all(r.status_code == 201 for r in (pm_m, dev_m, sec_m, view_m))

    # Project manager can create teams & assign members, but cannot manage org roles or audit logs
    pm_tok = pm["tokens"]["access_token"]
    dev_tok = dev["tokens"]["access_token"]
    sec_tok = sec["tokens"]["access_token"]
    viewer_tok = viewer["tokens"]["access_token"]

    team = await auth_client.post(
        f"/api/v1/orgs/{org_id}/teams",
        json={"name": "Core Migration Pod", "description": "Java 8 to 21 modernization"},
        headers=_bearer(pm_tok),
    )
    assert team.status_code == 201
    team_id = team.json()["data"]["id"]

    assign = await auth_client.post(
        f"/api/v1/orgs/{org_id}/teams/{team_id}/members",
        json={"membership_id": dev_m.json()["data"]["membership_id"]},
        headers=_bearer(pm_tok),
    )
    assert assign.status_code == 201
    assert assign.json()["data"]["member_count"] == 1

    # Developer & Viewer CANNOT create teams or read audit logs
    assert (
        await auth_client.post(
            f"/api/v1/orgs/{org_id}/teams",
            json={"name": "Unauthorized Team"},
            headers=_bearer(dev_tok),
        )
    ).status_code == 403
    assert (
        await auth_client.get(f"/api/v1/orgs/{org_id}/audit-logs", headers=_bearer(viewer_tok))
    ).status_code == 403
    assert (
        await auth_client.get(f"/api/v1/orgs/{org_id}/audit-logs", headers=_bearer(pm_tok))
    ).status_code == 403

    # Security Reviewer CAN read audit logs (and Admin too)
    sec_logs = await auth_client.get(
        f"/api/v1/orgs/{org_id}/audit-logs", headers=_bearer(sec_tok)
    )
    assert sec_logs.status_code == 200
    actions = {entry["action"] for entry in sec_logs.json()["data"]}
    assert "org.member_added" in actions
    assert "team.created" in actions
    assert "authz.denied" in actions

    # Cannot demote or remove the last org admin
    members = (
        await auth_client.get(f"/api/v1/orgs/{org_id}/members", headers=_bearer(admin_tok))
    ).json()["data"]
    admin_membership_id = next(m["membership_id"] for m in members if m["role"] == "org_admin")
    demote = await auth_client.patch(
        f"/api/v1/orgs/{org_id}/members/{admin_membership_id}",
        json={"role": "developer"},
        headers=_bearer(admin_tok),
    )
    assert demote.status_code == 409
    assert demote.json()["error"]["code"] == "LAST_ORG_ADMIN"

    # Cross-tenant isolation: unrelated user cannot view org members
    outsider = await _register(auth_client, email="outsider@example.com", org_name="Outside Org")
    cross = await auth_client.get(
        f"/api/v1/orgs/{org_id}/members", headers=_bearer(outsider["tokens"]["access_token"])
    )
    assert cross.status_code == 403

    # Verify tamper-evident SHA-256 audit log chain integrity and zero plaintext passwords
    async with auth_app.state.database.session_factory() as db:
        valid, checked = await verify_audit_chain(db)
        assert valid is True
        assert checked >= 10
        all_rows = (await db.execute(select(AuditLog))).scalars().all()
        for row in all_rows:
            assert STRONG_PASSWORD not in row.details_json
