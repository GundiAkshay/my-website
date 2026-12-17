"""Application configuration.

All runtime configuration is environment driven so the same image can run in
the Docker lab, in local development and in production without code changes.
"""

from __future__ import annotations

import logging
import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger("websentinel.config")

# Vercel sets this variable. Its functions have no persistent disk and do not
# keep background threads running, so several defaults differ there.
ON_VERCEL = bool(os.getenv("VERCEL"))

APP_NAME = "WebSentinel"
APP_VERSION = "1.1.0"


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip()
    if not url:
        if ON_VERCEL:
            raise RuntimeError("Set DATABASE_URL to a Postgres database in Vercel.")
        return "sqlite:///./data/websentinel.db"
    # Hosted providers give postgres:// URLs; SQLAlchemy needs the driver name.
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix) :]
    return url


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError:
        logger.warning("Invalid integer for %s=%r, falling back to %s", name, raw, default)
        return default


def _resolve_jwt_secret() -> str:
    """Prefer an explicit secret, otherwise persist a generated one.

    A stable secret keeps sessions alive across restarts. The file is created
    with owner-only permissions where the platform allows it.
    """

    explicit = os.getenv("JWT_SECRET", "").strip()
    if explicit:
        return explicit
    if ON_VERCEL:
        raise RuntimeError("Set JWT_SECRET in the Vercel environment variables.")

    secret_file = Path(
        os.getenv("JWT_SECRET_FILE", os.path.join(os.getenv("DATA_DIR", "."), ".jwt_secret"))
    )
    try:
        if secret_file.exists():
            stored = secret_file.read_text(encoding="utf-8").strip()
            if stored:
                return stored
        generated = secrets.token_urlsafe(48)
        secret_file.parent.mkdir(parents=True, exist_ok=True)
        secret_file.write_text(generated, encoding="utf-8")
        try:
            os.chmod(secret_file, 0o600)
        except OSError:
            pass
        logger.info("Generated persistent JWT secret at %s", secret_file)
        return generated
    except OSError as exc:
        logger.warning("Could not persist JWT secret (%s); using an ephemeral secret", exc)
        return secrets.token_urlsafe(48)


@dataclass(frozen=True)
class Settings:
    app_name: str = APP_NAME
    version: str = APP_VERSION

    # Storage ---------------------------------------------------------------
    database_url: str = field(
        default_factory=_database_url
    )
    data_dir: str = field(default_factory=lambda: os.getenv("DATA_DIR", "."))
    static_dir: str = field(default_factory=lambda: os.getenv("STATIC_DIR", ""))

    # Auth ------------------------------------------------------------------
    jwt_secret: str = field(default_factory=_resolve_jwt_secret)
    jwt_algorithm: str = "HS256"
    jwt_expires_minutes: int = field(
        default_factory=lambda: _env_int("JWT_EXPIRES_MINUTES", 720)
    )
    min_password_length: int = 10

    # Networking / scanner --------------------------------------------------
    scan_timeout: int = field(default_factory=lambda: _env_int("SCAN_TIMEOUT", 15))
    allow_private_network_scans: bool = field(
        default_factory=lambda: _env_bool("ALLOW_PRIVATE_NETWORK_SCANS", not ON_VERCEL)
    )
    trust_env_proxies: bool = field(
        default_factory=lambda: _env_bool("SCAN_TRUST_ENV_PROXIES", False)
    )
    public_url: str = field(
        default_factory=lambda: os.getenv("PUBLIC_URL", "http://localhost:8000").rstrip("/")
    )
    cors_origins: list[str] = field(
        default_factory=lambda: [
            origin.strip()
            for origin in os.getenv(
                "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
            ).split(",")
            if origin.strip()
        ]
    )

    # Mail ------------------------------------------------------------------
    smtp_host: str = field(default_factory=lambda: os.getenv("SMTP_HOST", "mailhog"))
    smtp_port: int = field(default_factory=lambda: _env_int("SMTP_PORT", 1025))
    smtp_user: str = field(default_factory=lambda: os.getenv("SMTP_USER", ""))
    smtp_password: str = field(default_factory=lambda: os.getenv("SMTP_PASSWORD", ""))
    smtp_starttls: bool = field(
        default_factory=lambda: _env_bool("SMTP_STARTTLS", False)
    )
    smtp_from: str = field(
        default_factory=lambda: os.getenv("SMTP_FROM", "alerts@websentinel.local")
    )
    alert_recipients: list[str] = field(
        default_factory=lambda: [
            addr.strip()
            for addr in os.getenv("ALERT_RECIPIENTS", "").split(",")
            if addr.strip()
        ]
    )
    alerts_enabled: bool = field(
        default_factory=lambda: _env_bool("ALERTS_ENABLED", not ON_VERCEL)
    )

    # Bundled lab -----------------------------------------------------------
    # The scanner itself runs inside the app container, so the compose stack
    # points these at the Nginx *service names*. The public URLs are what a
    # browser on the host clicks, so the UI never links to an unresolvable
    # Docker-internal hostname.
    lab_bad_https_url: str = field(
        default_factory=lambda: os.getenv("LAB_BAD_HTTPS_URL", "https://localhost:8081").rstrip("/")
    )
    lab_bad_http_url: str = field(
        default_factory=lambda: os.getenv("LAB_BAD_HTTP_URL", "http://localhost:8080").rstrip("/")
    )
    lab_good_https_url: str = field(
        default_factory=lambda: os.getenv("LAB_GOOD_HTTPS_URL", "https://localhost:8082").rstrip("/")
    )
    lab_bad_https_public_url: str = field(
        default_factory=lambda: (
            os.getenv("LAB_BAD_HTTPS_PUBLIC_URL", "").rstrip("/")
            or os.getenv("LAB_BAD_HTTPS_URL", "https://localhost:8081").rstrip("/")
        )
    )
    lab_bad_http_public_url: str = field(
        default_factory=lambda: (
            os.getenv("LAB_BAD_HTTP_PUBLIC_URL", "").rstrip("/")
            or os.getenv("LAB_BAD_HTTP_URL", "http://localhost:8080").rstrip("/")
        )
    )
    lab_good_https_public_url: str = field(
        default_factory=lambda: (
            os.getenv("LAB_GOOD_HTTPS_PUBLIC_URL", "").rstrip("/")
            or os.getenv("LAB_GOOD_HTTPS_URL", "https://localhost:8082").rstrip("/")
        )
    )
    mailhog_url: str = field(
        default_factory=lambda: os.getenv("MAILHOG_URL", "http://localhost:8025").rstrip("/")
    )

    # Scheduler -------------------------------------------------------------
    scheduler_enabled: bool = field(
        default_factory=lambda: _env_bool("SCHEDULER_ENABLED", not ON_VERCEL)
    )
    scan_interval_hours: int = field(
        default_factory=lambda: _env_int("SCAN_INTERVAL_HOURS", 24)
    )
    scheduler_first_run_delay_seconds: int = field(
        default_factory=lambda: _env_int("SCHEDULER_FIRST_RUN_DELAY", 120)
    )


settings = Settings()
