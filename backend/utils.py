"""Small shared helpers (time, ids, serialisation)."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from urllib.parse import urlparse, urlunparse


def utcnow() -> datetime:
    """Naive UTC timestamp, stored consistently across SQLite.

    SQLite has no native timezone support; normalising to naive UTC and adding
    the ``Z`` suffix at serialisation time avoids ambiguity.
    """

    return datetime.now(timezone.utc).replace(tzinfo=None)


def iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value.isoformat(timespec="seconds") + "Z"


def normalize_url(raw: str) -> str:
    """Normalise a user supplied URL to ``scheme://host[:port]/path``.

    Raises ``ValueError`` for anything that is not http(s) or lacks a host.
    """

    value = (raw or "").strip()
    if not value:
        raise ValueError("URL is required")
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", value):
        value = "https://" + value

    parsed = urlparse(value)
    scheme = parsed.scheme.lower()
    if scheme not in {"http", "https"}:
        raise ValueError("Only http:// and https:// targets are supported")
    if not parsed.hostname:
        raise ValueError("URL must include a hostname")
    if parsed.username or parsed.password:
        raise ValueError("URLs containing credentials are not supported")

    host = parsed.hostname.lower()
    try:
        port = parsed.port
    except ValueError as exc:  # invalid port number
        raise ValueError("Invalid port in URL") from exc

    if port is not None and not (1 <= port <= 65535):
        raise ValueError("Port must be between 1 and 65535")

    netloc = host
    if ":" in host:  # IPv6 literal
        netloc = f"[{host}]"
    if port and not ((scheme == "http" and port == 80) or (scheme == "https" and port == 443)):
        netloc = f"{netloc}:{port}"

    path = parsed.path or "/"
    return urlunparse((scheme, netloc, path, "", parsed.query, ""))


def origin_of(url: str) -> str:
    parsed = urlparse(url)
    scheme = parsed.scheme or "https"
    host = parsed.hostname or ""
    netloc = f"[{host}]" if ":" in host else host
    if parsed.port and not (
        (scheme == "http" and parsed.port == 80) or (scheme == "https" and parsed.port == 443)
    ):
        netloc = f"{netloc}:{parsed.port}"
    return f"{scheme}://{netloc}"


def truncate(value: str | None, limit: int = 400) -> str:
    if not value:
        return ""
    text = str(value).replace("\r", " ").replace("\n", " ").strip()
    return text if len(text) <= limit else text[: limit - 1] + "\u2026"
