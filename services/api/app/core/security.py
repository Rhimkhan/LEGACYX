"""Cryptographic helpers for Argon2id password hashing, JWT access tokens, and opaque tokens."""

from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from fastapi import status

from app.core.config import Settings
from app.core.exceptions import AppError

# OWASP-aligned Argon2id defaults (memory=64 MiB, time=3, parallelism=4)
_password_hasher = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=4)


def ensure_utc(dt: datetime) -> datetime:
    """Normalize naive datetimes (e.g. from SQLite) to timezone-aware UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def hash_password(plain_password: str) -> str:
    """Hash a password with Argon2id. Never store or log plain_password."""
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Constant-time Argon2id password verification."""
    try:
        return _password_hasher.verify(password_hash, plain_password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def needs_password_rehash(password_hash: str) -> bool:
    """Return True if stored hash parameters should be upgraded."""
    try:
        return _password_hasher.check_needs_rehash(password_hash)
    except InvalidHashError:
        return True


def generate_refresh_token() -> str:
    """Generate a high-entropy opaque refresh token (384 bits of randomness)."""
    return secrets.token_urlsafe(48)


def hash_opaque_token(token: str) -> str:
    """Return SHA-256 hex digest for storing opaque refresh tokens safely."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def compute_audit_hash(prev_hash: str, canonical_payload: str) -> str:
    """Compute SHA-256 link for tamper-evident append-only audit log chains."""
    material = f"{prev_hash}|{canonical_payload}".encode()
    return hashlib.sha256(material).hexdigest()


def require_jwt_secret(settings: Settings) -> str:
    """Return the configured JWT signing key or fail closed."""
    secret = settings.jwt_secret_key
    if not secret or secret.startswith("CHANGE_ME") or len(secret) < 32:
        raise AppError(
            "Authentication signing key is missing or too weak (minimum 32 characters).",
            code="AUTH_MISCONFIGURED",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    return secret


def create_access_token(
    settings: Settings,
    *,
    user_id: UUID,
    session_id: UUID,
    org_id: UUID,
    role: str,
) -> tuple[str, int, datetime]:
    """Mint a short-lived signed JWT access token.

    Returns (encoded_token, expires_in_seconds, expires_at_utc).
    """
    secret = require_jwt_secret(settings)
    now = datetime.now(UTC)
    expires_in = settings.jwt_access_token_expire_minutes * 60
    expires_at = now + timedelta(seconds=expires_in)

    claims: dict[str, Any] = {
        "sub": str(user_id),
        "sid": str(session_id),
        "org_id": str(org_id),
        "role": role,
        "typ": "access",
        "jti": str(uuid4()),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(claims, secret, algorithm=settings.jwt_algorithm)
    return token, expires_in, expires_at


def decode_access_token(settings: Settings, token: str) -> dict[str, Any]:
    """Verify signature, expiration, issuer, audience, and token type."""
    secret = require_jwt_secret(settings)
    try:
        payload: dict[str, Any] = jwt.decode(
            token,
            secret,
            algorithms=[settings.jwt_algorithm],
            issuer=settings.jwt_issuer,
            audience=settings.jwt_audience,
            options={"require": ["sub", "sid", "org_id", "role", "typ", "exp", "iat", "jti"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise AppError(
            "Access token has expired.",
            code="TOKEN_EXPIRED",
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise AppError(
            "Invalid access token.",
            code="INVALID_TOKEN",
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc

    if payload.get("typ") != "access":
        raise AppError(
            "Invalid token type.",
            code="INVALID_TOKEN_TYPE",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    return payload
