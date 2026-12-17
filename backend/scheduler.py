"""Background scheduling.

Every ``SCAN_INTERVAL_HOURS`` (24h by default) all verified sites -- and the
local lab sites, which are exempt from ownership verification -- are re-scanned.
When a scan makes things worse (new high/critical finding, severity increase or
a score drop) an alert is delivered over SMTP. The Docker lab routes that to
MailHog, so regressions are visible without any external mail provider.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy import or_

from backend.config import settings
from backend.database import SessionLocal
from backend.models import Site
from backend.services import (
    ScanBusyError,
    detect_change,
    get_latest_scan,
    run_site_scan,
    send_regression_alert,
)

logger = logging.getLogger("websentinel.scheduler")

_scheduler: BackgroundScheduler | None = None
JOB_ID = "websentinel-periodic-scan"


def _scheduled_scan_all() -> None:
    logger.info("Scheduled scan run starting")
    db = SessionLocal()
    scanned = 0
    alerts = 0
    try:
        sites = (
            db.query(Site)
            .filter(or_(Site.verified.is_(True), Site.is_local.is_(True)))
            .order_by(Site.id.asc())
            .all()
        )
        for site in sites:
            previous = get_latest_scan(db, site.id)
            try:
                scan = run_site_scan(db, site, trigger="scheduled")
            except ScanBusyError:
                logger.info("Skipping %s: a scan is already in progress", site.url)
                continue
            scanned += 1
            if scan.status != "completed":
                logger.warning("Scheduled scan failed for %s: %s", site.url, scan.error)
                continue
            change = detect_change(previous, scan)
            if change["events"]:
                if send_regression_alert(db, site, previous, scan, change):
                    alerts += 1
                logger.info(
                    "Regression detected on %s (score %s -> %s): %s",
                    site.url,
                    previous.score if previous else "n/a",
                    scan.score,
                    ", ".join(event["type"] for event in change["events"]),
                )
        logger.info("Scheduled scan run finished: %s scanned, %s alerts", scanned, alerts)
    except Exception:  # pragma: no cover - scheduler must never die
        logger.exception("Scheduled scan run crashed")
    finally:
        db.close()


def start_scheduler() -> BackgroundScheduler | None:
    global _scheduler
    if not settings.scheduler_enabled:
        logger.info("Scheduler disabled by configuration")
        return None
    if _scheduler is not None and _scheduler.running:
        return _scheduler

    _scheduler = BackgroundScheduler(
        timezone=timezone.utc,
        job_defaults={"coalesce": True, "max_instances": 1, "misfire_grace_time": 3600},
    )
    first_run = datetime.now(timezone.utc) + timedelta(
        seconds=settings.scheduler_first_run_delay_seconds
    )
    _scheduler.add_job(
        _scheduled_scan_all,
        trigger="interval",
        hours=settings.scan_interval_hours,
        id=JOB_ID,
        next_run_time=first_run,
        replace_existing=True,
    )
    _scheduler.start()
    logger.info(
        "Scheduler started: every %sh, first run at %s",
        settings.scan_interval_hours,
        first_run.isoformat(),
    )
    return _scheduler


def shutdown_scheduler() -> None:
    global _scheduler
    if _scheduler is not None and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")
    _scheduler = None


def scheduler_status() -> dict:
    if _scheduler is None or not _scheduler.running:
        return {
            "enabled": settings.scheduler_enabled,
            "running": False,
            "interval_hours": settings.scan_interval_hours,
            "next_run_at": None,
        }
    job = _scheduler.get_job(JOB_ID)
    return {
        "enabled": True,
        "running": True,
        "interval_hours": settings.scan_interval_hours,
        "next_run_at": job.next_run_time.isoformat() if job and job.next_run_time else None,
    }


def trigger_scheduled_run_now() -> None:
    """Run the periodic job immediately in the scheduler's executor."""

    if _scheduler is None or not _scheduler.running:
        raise RuntimeError("Scheduler is not running")
    _scheduler.modify_job(JOB_ID, next_run_time=datetime.now(timezone.utc))
