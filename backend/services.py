"""Domain services: sites, scans, regressions and report assembly.

Routes and the scheduler both call into this module so behaviour cannot drift
between an interactive scan and a background scan.
"""

from __future__ import annotations

import logging
import threading
from datetime import timedelta
from urllib.parse import urlparse

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from backend import scorer
from backend.branding import get_branding
from backend.config import settings
from backend.mailer import render_regression_email, send_mail
from backend.models import Finding, Scan, Site, User
from backend.netguard import METADATA_HOSTS, is_local_hostname
from backend.scanner import ScanError, WebsiteScanner
from backend.utils import iso, normalize_url, utcnow
from backend.verification import new_token, verification_instructions

logger = logging.getLogger("websentinel.services")

LIMITED_SITES = 100
_scan_locks: dict[int, threading.Lock] = {}
_locks_guard = threading.Lock()


class ScanBusyError(RuntimeError):
    """A scan is already running for this site."""


def _lock_for(site_id: int) -> threading.Lock:
    with _locks_guard:
        return _scan_locks.setdefault(site_id, threading.Lock())


def lab_targets() -> list[dict]:
    """The bundled fixtures.

    ``url`` is what the scanner fetches. ``public_url`` is what the operator
    opens in a browser. They differ inside Docker, where the app reaches the
    fixtures by service name while the browser reaches them on localhost.
    """

    return [
        {
            "url": settings.lab_bad_https_url,
            "public_url": settings.lab_bad_https_public_url,
            "role": "insecure nginx",
            "label": "Lab / insecure Nginx (TLS 1.0, missing headers, exposed files)",
        },
        {
            "url": settings.lab_bad_http_url,
            "public_url": settings.lab_bad_http_public_url,
            "role": "plaintext listener",
            "label": "Lab / plaintext listener (no HTTPS redirect, insecure cookie)",
        },
        {
            "url": settings.lab_good_https_url,
            "public_url": settings.lab_good_https_public_url,
            "role": "hardened nginx",
            "label": "Lab / hardened Nginx (TLS 1.3, strict headers)",
        },
    ]


def _port_of(parsed) -> int:
    return parsed.port or (443 if parsed.scheme == "https" else 80)


def display_url_for(site: Site) -> str:
    """Swap a Docker-internal lab address for its browser-facing equivalent."""

    parsed = urlparse(site.url)
    for target in lab_targets():
        candidate = urlparse(target["url"])
        if (
            parsed.scheme == candidate.scheme
            and parsed.hostname == candidate.hostname
            and _port_of(parsed) == _port_of(candidate)
        ):
            return target["public_url"]
    return site.url


# --------------------------------------------------------------------------- #
# Serialisation
# --------------------------------------------------------------------------- #
def finding_to_dict(finding: Finding) -> dict:
    return {
        "id": finding.id,
        "check_id": finding.check_id,
        "title": finding.title,
        "category": finding.category,
        "severity": finding.severity,
        "description": finding.description,
        "evidence": finding.evidence,
        "fix_nginx": finding.fix_nginx,
        "fix_apache": finding.fix_apache,
        "weight": finding.weight,
    }


def scan_to_dict(scan: Scan, include_findings: bool = True) -> dict:
    payload = {
        "id": scan.id,
        "site_id": scan.site_id,
        "status": scan.status,
        "score": scan.score,
        "grade": scan.grade,
        "duration_ms": scan.duration_ms,
        "trigger": scan.trigger,
        "error": scan.error,
        "created_at": iso(scan.created_at),
        "summary": (scan.raw_data or {}).get("checks", {}),
        "sections": (scan.raw_data or {}).get("sections", []),
        "raw_data": scan.raw_data or {},
    }
    if include_findings:
        payload["findings"] = [finding_to_dict(finding) for finding in scan.findings]
    return payload


def get_latest_scan(db: Session, site_id: int) -> Scan | None:
    return (
        db.query(Scan)
        .filter(Scan.site_id == site_id)
        .order_by(Scan.created_at.desc(), Scan.id.desc())
        .first()
    )


def site_to_dict(db: Session, site: Site) -> dict:
    latest = get_latest_scan(db, site.id)
    critical = 0
    if latest is not None:
        critical = sum(1 for finding in latest.findings if finding.severity == "critical")
    return {
        "id": site.id,
        "url": site.url,
        "display_url": display_url_for(site),
        "label": site.label,
        "hostname": site.hostname,
        "port": site.port,
        "scheme": site.scheme,
        "is_local": bool(site.is_local),
        "verified": bool(site.verified),
        "verified_at": iso(site.verified_at),
        "verification_method": site.verification_method,
        "ownership_token": site.ownership_token,
        "created_at": iso(site.created_at),
        "last_scanned_at": iso(site.last_scanned_at),
        "latest_score": latest.score if latest else None,
        "latest_grade": latest.grade if latest else None,
        "latest_scan_at": iso(latest.created_at) if latest else None,
        "latest_scan_id": latest.id if latest else None,
        "latest_scan_status": latest.status if latest else None,
        "open_critical": critical,
    }


# --------------------------------------------------------------------------- #
# Sites
# --------------------------------------------------------------------------- #
def create_site(db: Session, user: User, raw_url: str, label: str = "") -> Site:
    url = normalize_url(raw_url)
    parsed = urlparse(url)
    hostname = (parsed.hostname or "").lower()
    if not hostname:
        raise ValueError("URL must include a hostname")
    if hostname in METADATA_HOSTS:
        raise ValueError("Cloud metadata endpoints cannot be registered")

    existing_count = db.query(func.count(Site.id)).filter(Site.user_id == user.id).scalar()
    if existing_count and existing_count >= LIMITED_SITES:
        raise ValueError(f"Site limit reached ({LIMITED_SITES})")

    existing = (
        db.query(Site)
        .filter(Site.user_id == user.id, Site.url == url)
        .first()
    )
    if existing is not None:
        return existing

    local = is_local_hostname(hostname)
    site = Site(
        user_id=user.id,
        url=url,
        label=(label or "").strip(),
        hostname=hostname,
        port=parsed.port or (443 if parsed.scheme == "https" else 80),
        scheme=parsed.scheme,
        is_local=local,
        ownership_token=new_token(),
        verified=local,
        verified_at=utcnow() if local else None,
        verification_method="local" if local else None,
    )
    db.add(site)
    db.commit()
    db.refresh(site)
    return site


def create_lab_sites(db: Session, user: User) -> list[Site]:
    """Register the bundled Docker lab targets (idempotent).

    Lab addresses are service names inside compose, so they are marked local and
    verified explicitly: the ownership gate protects third-party domains, and
    these fixtures ship with the application.
    """

    created: list[Site] = []
    for target in lab_targets():
        site = create_site(db, user, target["url"], target["label"])
        if not (site.is_local and site.verified):
            site.is_local = True
            site.verified = True
            site.verified_at = site.verified_at or utcnow()
            site.verification_method = "local"
            db.commit()
            db.refresh(site)
        created.append(site)
    return created


def site_instructions(site: Site) -> dict:
    return verification_instructions(site)


# --------------------------------------------------------------------------- #
# Scans
# --------------------------------------------------------------------------- #
def run_site_scan(db: Session, site: Site, trigger: str = "manual") -> Scan:
    lock = _lock_for(site.id)
    if not lock.acquire(blocking=False):
        raise ScanBusyError("A scan is already running for this site")

    try:
        scanner = WebsiteScanner(
            site.url,
            timeout=settings.scan_timeout,
            allow_private=settings.allow_private_network_scans,
            trust_env_proxies=settings.trust_env_proxies,
        )
        try:
            report = scanner.run()
        except ScanError as exc:
            scan = Scan(
                site_id=site.id,
                status="failed",
                score=0,
                grade="F",
                duration_ms=0,
                trigger=trigger,
                error=str(exc),
                raw_data={"error": str(exc), "target": {"url": site.url}},
            )
            db.add(scan)
            site.last_scanned_at = utcnow()
            db.commit()
            db.refresh(scan)
            logger.info("Scan failed for %s: %s", site.url, exc)
            return scan
        except Exception as exc:  # pragma: no cover - defensive boundary
            db.rollback()
            logger.exception("Unexpected scanner failure for %s", site.url)
            scan = Scan(
                site_id=site.id,
                status="failed",
                score=0,
                grade="F",
                trigger=trigger,
                error=f"Unexpected scanner failure: {exc}",
                raw_data={"error": str(exc)},
            )
            db.add(scan)
            site.last_scanned_at = utcnow()
            db.commit()
            db.refresh(scan)
            return scan

        scan = Scan(
            site_id=site.id,
            status="completed",
            score=report.score,
            grade=report.grade,
            duration_ms=report.duration_ms,
            trigger=trigger,
            raw_data=report.raw_data,
        )
        db.add(scan)
        db.flush()
        for finding in report.findings:
            db.add(Finding(scan_id=scan.id, **finding))
        site.last_scanned_at = utcnow()
        db.commit()
        db.refresh(scan)
        logger.info(
            "Scan completed for %s: score=%s grade=%s findings=%s in %sms",
            site.url,
            report.score,
            report.grade,
            len(report.findings),
            report.duration_ms,
        )
        return scan
    finally:
        lock.release()


def ensure_scan_allowed(site: Site) -> None:
    """The ownership gate.

    A site that is neither verified nor a local lab target is never scanned.
    The caller turns this into an HTTP 403 with instructions.
    """

    if site.verified or site.is_local:
        return
    raise PermissionError("Ownership verification is required before scanning")


def scan_user_sites(db: Session, user: User, trigger: str = "manual") -> tuple[list[Scan], int]:
    """Scan every eligible site belonging to one user.

    Returns the completed scans plus the number of sites skipped because a scan
    was already running for them.
    """

    sites = (
        db.query(Site)
        .filter(
            Site.user_id == user.id,
            or_(Site.verified.is_(True), Site.is_local.is_(True)),
        )
        .order_by(Site.id.asc())
        .all()
    )
    scans: list[Scan] = []
    skipped = 0
    for site in sites:
        previous = get_latest_scan(db, site.id)
        try:
            scan = run_site_scan(db, site, trigger=trigger)
        except ScanBusyError:
            skipped += 1
            continue
        if trigger == "scheduled" and scan.status == "completed":
            change = detect_change(previous, scan)
            if change["events"]:
                send_regression_alert(db, site, previous, scan, change)
        scans.append(scan)
    return scans, skipped


# --------------------------------------------------------------------------- #
# Regression detection
# --------------------------------------------------------------------------- #
def detect_change(previous: Scan | None, current: Scan) -> dict:
    result: dict = {"events": [], "resolved": []}
    if current.status != "completed":
        return result

    if previous is None or previous.status != "completed":
        return result

    delta = current.score - previous.score
    if delta <= -5:
        result["events"].append(
            {
                "type": "score_drop",
                "title": f"Posture score dropped from {previous.score} to {current.score}",
                "severity": "high" if delta <= -15 else "medium",
                "detail": f"{delta} points",
                "check_id": None,
            }
        )

    previous_map = {finding.check_id: finding for finding in previous.findings}
    current_map = {finding.check_id: finding for finding in current.findings}

    for check_id, finding in current_map.items():
        old = previous_map.get(check_id)
        if old is None:
            if scorer.severity_rank(finding.severity) >= scorer.severity_rank("high"):
                result["events"].append(
                    {
                        "type": "new_finding",
                        "title": finding.title,
                        "severity": finding.severity,
                        "detail": f"New {finding.severity} finding",
                        "check_id": check_id,
                    }
                )
        elif scorer.severity_rank(finding.severity) > scorer.severity_rank(old.severity):
            result["events"].append(
                {
                    "type": "escalated",
                    "title": finding.title,
                    "severity": finding.severity,
                    "detail": f"{old.severity} -> {finding.severity}",
                    "check_id": check_id,
                }
            )

    for check_id, finding in previous_map.items():
        if check_id not in current_map:
            result["resolved"].append(
                {"title": finding.title, "severity": finding.severity, "check_id": check_id}
            )

    return result


def send_regression_alert(
    db: Session, site: Site, previous: Scan | None, current: Scan, change: dict
) -> bool:
    if not settings.alerts_enabled or not change.get("events"):
        return False
    subject, html_body, text_body = render_regression_email(
        site, previous, current, change, branding=get_branding(db)
    )
    return send_mail(subject, html_body, text_body)


# --------------------------------------------------------------------------- #
# Reports
# --------------------------------------------------------------------------- #
def build_report(db: Session, site: Site, scan: Scan, user: User) -> dict:
    findings = scorer.sort_findings([finding_to_dict(finding) for finding in scan.findings])
    counts = scorer.severity_counts(findings)
    raw = scan.raw_data or {}
    summary = {
        "score": scan.score,
        "grade": scan.grade,
        "verdict": scorer.verdict_for(scan.score),
        "severity_counts": counts,
        "failed_checks": len(findings),
        "sections": raw.get("sections", []),
        "scanned_at": iso(scan.created_at),
        "duration_ms": scan.duration_ms,
        "engine": "WebSentinel deterministic scanner",
        "final_url": (raw.get("http") or {}).get("final_url"),
        "status_code": (raw.get("http") or {}).get("status_code"),
    }
    methodology = [
        {
            "family": "Security headers",
            "detail": "Content-Security-Policy, Strict-Transport-Security, X-Frame-Options, X-Content-Type-Options, Referrer-Policy and Permissions-Policy, including value-level parsing.",
        },
        {
            "family": "Cookie flags",
            "detail": "Secure, HttpOnly and SameSite on every Set-Cookie header observed across the redirect chain, plus __Host-/__Secure- prefix checks.",
        },
        {
            "family": "TLS configuration",
            "detail": "Protocol versions (TLS 1.0-1.3), weak cipher suites, certificate validity window and trust, via SSLyze with a standard-library fallback.",
        },
        {
            "family": "Redirect behaviour",
            "detail": "Whether the plaintext HTTP listener issues a permanent redirect to HTTPS and whether it serves content directly.",
        },
        {
            "family": "Exposed files",
            "detail": "Signature-validated probes for /.env, /.git/config and /backup.zip. Soft-404 pages are ignored.",
        },
        {
            "family": "Mixed content",
            "detail": "Parsing of the rendered HTML for http:// subresources and inline styles on an HTTPS page.",
        },
    ]
    brand = get_branding(db)
    return {
        "report_id": f"WS-{scan.id:05d}-{site.id:03d}",
        "generated_at": iso(utcnow()),
        "generated_for": user.email,
        "app_name": brand["app_name"],
        "app_version": settings.version,
        "branding": brand,
        "site": {
            "id": site.id,
            "url": site.url,
            "display_url": display_url_for(site),
            "hostname": site.hostname,
            "label": site.label,
            "is_local": bool(site.is_local),
            "verified": bool(site.verified),
            "verification_method": site.verification_method,
            "verified_at": iso(site.verified_at),
        },
        "scan": {
            "id": scan.id,
            "status": scan.status,
            "trigger": scan.trigger,
            "created_at": iso(scan.created_at),
            "score": scan.score,
            "grade": scan.grade,
            "duration_ms": scan.duration_ms,
            "error": scan.error,
        },
        "summary": summary,
        "findings": findings,
        "methodology": methodology,
        "verification": {
            "verified": bool(site.verified),
            "method": site.verification_method,
            "checked_at": iso(site.verified_at),
            "note": (
                "Local lab target: ownership verification is bypassed."
                if site.is_local
                else "Ownership was proven with a DNS TXT record or a hosted token file."
            ),
        },
    }


def dashboard_summary(db: Session, user_id: int) -> dict:
    sites = db.query(Site).filter(Site.user_id == user_id).all()
    site_ids = [site.id for site in sites]
    verified = sum(1 for site in sites if site.verified)
    empty = {
        "sites_total": len(sites),
        "sites_verified": verified,
        "sites_pending": len(sites) - verified,
        "average_score": None,
        "critical_total": 0,
        "high_total": 0,
        "scans_last_24h": 0,
        "last_scan_at": None,
    }
    if not site_ids:
        return empty

    scores = [
        row[0]
        for row in db.query(Scan.score)
        .filter(Scan.site_id.in_(site_ids), Scan.status == "completed")
        .all()
    ]

    latest_ids: list[int] = []
    seen: set[int] = set()
    for scan in (
        db.query(Scan)
        .filter(Scan.site_id.in_(site_ids))
        .order_by(Scan.created_at.desc(), Scan.id.desc())
        .all()
    ):
        if scan.site_id not in seen:
            seen.add(scan.site_id)
            latest_ids.append(scan.id)

    critical_total = 0
    high_total = 0
    if latest_ids:
        for severity, count in (
            db.query(Finding.severity, func.count(Finding.id))
            .filter(Finding.scan_id.in_(latest_ids))
            .group_by(Finding.severity)
            .all()
        ):
            if severity == "critical":
                critical_total = count
            elif severity == "high":
                high_total = count

    last = (
        db.query(Scan)
        .filter(Scan.site_id.in_(site_ids))
        .order_by(Scan.created_at.desc(), Scan.id.desc())
        .first()
    )
    scans_last_24h = (
        db.query(func.count(Scan.id))
        .filter(
            Scan.site_id.in_(site_ids),
            Scan.created_at >= utcnow() - timedelta(hours=24),
        )
        .scalar()
    ) or 0

    return {
        "sites_total": len(sites),
        "sites_verified": verified,
        "sites_pending": len(sites) - verified,
        "average_score": int(round(sum(scores) / len(scores))) if scores else None,
        "critical_total": critical_total,
        "high_total": high_total,
        "scans_last_24h": scans_last_24h,
        "last_scan_at": iso(last.created_at) if last else None,
    }
