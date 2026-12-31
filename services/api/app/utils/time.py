"""Utility helpers for timestamps and safe string redaction."""

from __future__ import annotations

from datetime import UTC, datetime
from urllib.parse import urlsplit, urlunsplit


def utc_now() -> datetime:
    """Return the current timezone-aware UTC datetime."""
    return datetime.now(UTC)


def utc_now_iso() -> str:
    """Return the current UTC timestamp as an ISO-8601 string."""
    return utc_now().isoformat()


def redact_url_credentials(url: str) -> str:
    """Return a URL with any embedded username/password masked."""
    try:
        parts = urlsplit(url)
        if not parts.hostname:
            return url
        if parts.password is None and parts.username is None:
            return url
        host = parts.hostname
        if ":" in host:
            host = f"[{host}]"
        netloc = f"***:***@{host}"
        if parts.port:
            netloc = f"{netloc}:{parts.port}"
        return urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))
    except Exception:
        return "<redacted-url>"
