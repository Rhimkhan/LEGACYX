"""Append-only, SHA-256 hash-chained audit logging service."""

from __future__ import annotations

import json
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import compute_audit_hash
from app.models.auth import AuditLog

GENESIS_HASH = "0" * 64

_SENSITIVE_KEY_PARTS = ("password", "secret", "token", "authorization", "private_key")


def _sanitize_details(details: dict[str, Any] | None) -> dict[str, Any]:
    """Ensure sensitive values are never written to audit logs."""
    if not details:
        return {}
    cleaned: dict[str, Any] = {}
    for key, value in details.items():
        lower_key = key.lower()
        if any(part in lower_key for part in _SENSITIVE_KEY_PARTS):
            cleaned[key] = "[REDACTED]"
        else:
            cleaned[key] = value
    return cleaned


def _canonical_entry_payload(
    *,
    seq: int,
    org_id: UUID | None,
    actor_user_id: UUID | None,
    action: str,
    resource_type: str,
    resource_id: str | None,
    outcome: str,
    details_json: str,
) -> str:
    return json.dumps(
        {
            "seq": seq,
            "org_id": str(org_id) if org_id else None,
            "actor_user_id": str(actor_user_id) if actor_user_id else None,
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "outcome": outcome,
            "details_json": details_json,
        },
        sort_keys=True,
        separators=(",", ":"),
    )


async def record_audit_event(
    db: AsyncSession,
    *,
    action: str,
    resource_type: str,
    outcome: str = "success",
    org_id: UUID | None = None,
    actor_user_id: UUID | None = None,
    resource_id: str | None = None,
    ip_address: str | None = None,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    """Append a tamper-evident hash-chained audit record."""
    latest = (
        await db.execute(select(AuditLog).order_by(AuditLog.seq.desc()).limit(1))
    ).scalar_one_or_none()
    next_seq = (latest.seq + 1) if latest else 1
    prev_hash = latest.entry_hash if latest else GENESIS_HASH

    safe_details = _sanitize_details(details)
    details_json = json.dumps(safe_details, sort_keys=True, separators=(",", ":"), default=str)
    canonical = _canonical_entry_payload(
        seq=next_seq,
        org_id=org_id,
        actor_user_id=actor_user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        outcome=outcome,
        details_json=details_json,
    )
    entry_hash = compute_audit_hash(prev_hash, canonical)

    entry = AuditLog(
        seq=next_seq,
        org_id=org_id,
        actor_user_id=actor_user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        outcome=outcome,
        ip_address=ip_address,
        details_json=details_json,
        prev_hash=prev_hash,
        entry_hash=entry_hash,
    )
    db.add(entry)
    await db.flush()
    return entry


async def verify_audit_chain(db: AsyncSession) -> tuple[bool, int]:
    """Verify hash-chain integrity across all audit entries.

    Returns (is_valid, checked_count).
    """
    rows = (await db.execute(select(AuditLog).order_by(AuditLog.seq.asc()))).scalars().all()
    expected_prev = GENESIS_HASH
    for row in rows:
        if row.prev_hash != expected_prev:
            return False, row.seq
        canonical = _canonical_entry_payload(
            seq=row.seq,
            org_id=row.org_id,
            actor_user_id=row.actor_user_id,
            action=row.action,
            resource_type=row.resource_type,
            resource_id=row.resource_id,
            outcome=row.outcome,
            details_json=row.details_json,
        )
        if compute_audit_hash(expected_prev, canonical) != row.entry_hash:
            return False, row.seq
        expected_prev = row.entry_hash
    return True, len(rows)


async def count_audit_logs(db: AsyncSession, org_id: UUID) -> int:
    result = await db.execute(select(func.count(AuditLog.id)).where(AuditLog.org_id == org_id))
    return int(result.scalar_one())
