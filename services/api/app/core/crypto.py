"""Authenticated encryption for stored GitHub tokens and HMAC webhook verification."""

from __future__ import annotations

import hashlib
import hmac

from cryptography.fernet import Fernet, InvalidToken
from fastapi import status

from app.core.config import Settings
from app.core.exceptions import AppError


def _get_fernet(settings: Settings) -> Fernet:
    key = settings.github_token_encryption_key
    if not key or key.startswith("CHANGE_ME"):
        raise AppError(
            "GitHub token encryption key is not configured.",
            code="GITHUB_ENCRYPTION_NOT_CONFIGURED",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    try:
        return Fernet(key.encode("utf-8"))
    except (ValueError, TypeError) as exc:
        raise AppError(
            "GitHub token encryption key is invalid (expected a Fernet key).",
            code="GITHUB_ENCRYPTION_KEY_INVALID",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        ) from exc


def encrypt_secret(settings: Settings, plaintext: str) -> str:
    """Encrypt a sensitive credential using Fernet (AES-CBC + HMAC-SHA256)."""
    return _get_fernet(settings).encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_secret(settings: Settings, ciphertext: str) -> str:
    """Decrypt a stored Fernet ciphertext back into memory only."""
    try:
        return _get_fernet(settings).decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise AppError(
            "Stored GitHub credential could not be decrypted.",
            code="CREDENTIAL_DECRYPT_FAILED",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        ) from exc


def verify_github_webhook_signature(
    secret: str | None,
    raw_body: bytes,
    signature_header: str | None,
) -> bool:
    """Constant-time verification of GitHub's X-Hub-Signature-256 header."""
    if not secret or secret.startswith("CHANGE_ME"):
        raise AppError(
            "GitHub webhook secret is not configured.",
            code="WEBHOOK_NOT_CONFIGURED",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    if not signature_header or not signature_header.startswith("sha256="):
        return False

    expected_digest = hmac.new(
        secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    provided_digest = signature_header.removeprefix("sha256=").strip().lower()
    return hmac.compare_digest(expected_digest, provided_digest)
