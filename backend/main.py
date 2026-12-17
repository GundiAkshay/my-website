"""WebSentinel HTTP API and SPA host."""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func
from sqlalchemy.orm import Session

import jwt
from urllib.parse import quote

from backend import branding, content
from backend import report as report_renderer
from backend import scheduler as scheduler_module
from backend import services, verification
from backend.config import settings
from backend.database import get_db, init_db
from backend.models import ApiKey, Scan, Site, User
from backend.schemas import (
    ApiKeyCreate,
    BrandingUpdate,
    LoginRequest,
    ScanRequest,
    SiteCreate,
    SiteUpdate,
    UserCreate,
    VerifyRequest,
)
from backend.security import (
    create_access_token,
    create_scope_token,
    decode_scope_token,
    generate_api_key,
    get_current_user,
    hash_password,
    login_throttle,
    require_admin,
    verify_password,
)
from backend.utils import iso, utcnow
from backend.verification import verification_instructions

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("websentinel.main")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    scheduler_module.start_scheduler()
    logger.info("%s %s ready", settings.app_name, settings.version)
    yield
    scheduler_module.shutdown_scheduler()


app = FastAPI(
    title=f"{settings.app_name} API",
    version=settings.version,
    description=(
        "Website security posture scanner: headers, cookies, TLS, redirects, "
        "exposed files and mixed content, gated by domain ownership verification."
    ),
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

api = APIRouter(prefix="/api")


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _owned_site(db: Session, user: User, site_id: int) -> Site:
    site = (
        db.query(Site)
        .filter(Site.id == site_id, Site.user_id == user.id)
        .first()
    )
    if site is None:
        raise HTTPException(status_code=404, detail="Site not found")
    return site


def _owned_scan(db: Session, user: User, scan_id: int) -> tuple[Scan, Site]:
    scan = db.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail="Scan not found")
    site = db.get(Site, scan.site_id)
    if site is None or site.user_id != user.id:
        raise HTTPException(status_code=404, detail="Scan not found")
    return scan, site


def _unverified_response(site: Site) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail={
            "code": "ownership_required",
            "message": (
                "This domain has not been verified. Prove ownership with a DNS TXT "
                "record or a hosted token file, then retry. Local lab targets are exempt."
            ),
            "verification": verification_instructions(site),
        },
    )


def _user_payload(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "is_admin": user.is_admin,
        "created_at": iso(user.created_at),
    }


# --------------------------------------------------------------------------- #
# System
# --------------------------------------------------------------------------- #
@api.get("/health", tags=["system"])
def health() -> dict:
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.version,
        "time": iso(utcnow()),
    }


@api.get("/system/status", tags=["system"])
def system_status(db: Session = Depends(get_db)) -> dict:
    return {
        "app": branding.get_branding(db)["app_name"],
        "version": settings.version,
        "public_url": settings.public_url,
        "scheduler": scheduler_module.scheduler_status(),
        "scan_timeout_seconds": settings.scan_timeout,
        "allow_private_network_scans": settings.allow_private_network_scans,
        "alerts_enabled": settings.alerts_enabled,
        "alert_recipients": settings.alert_recipients,
        "lab_targets": [
            {
                "url": target["url"],
                "public_url": target["public_url"],
                "role": target["role"],
            }
            for target in services.lab_targets()
        ],
        "mailhog_url": settings.mailhog_url,
    }


# --------------------------------------------------------------------------- #
# Authentication
# --------------------------------------------------------------------------- #
@api.get("/auth/status", tags=["auth"])
def auth_status(db: Session = Depends(get_db)) -> dict:
    brand = branding.get_branding(db)
    count = db.query(func.count(User.id)).scalar() or 0
    admins = db.query(func.count(User.id)).filter(User.role == "admin").scalar() or 0
    return {
        "has_users": count > 0,
        "has_admin": admins > 0,
        # Scanner self-registration stays open; the first account is the admin.
        "registration_open": True,
        "app_name": brand["app_name"],
        "tagline": brand["tagline"],
        "version": settings.version,
    }


@api.get("/branding", tags=["system"])
def public_branding(db: Session = Depends(get_db)) -> dict:
    return branding.get_branding(db)


@api.put("/admin/branding", tags=["admin"])
def update_branding(
    payload: BrandingUpdate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    try:
        values = branding.update_branding(db, payload.model_dump(exclude_unset=True))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"branding": values}


@api.get("/content", tags=["system"])
def public_content(db: Session = Depends(get_db)) -> dict:
    return content.get_content(db)


@api.put("/admin/content", tags=["admin"])
def update_content(
    payload: dict[str, str],
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    try:
        values = content.update_content(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"content": values}


@api.post("/admin/docs-token", tags=["admin"])
def docs_token(admin: User = Depends(require_admin)) -> dict:
    token, expires_in = create_scope_token(admin, "docs", minutes=5)
    return {
        "token": token,
        "url": f"/api/docs?token={quote(token)}",
        "expires_in": expires_in,
        "note": "Administrator-only API reference. The link expires in five minutes.",
    }


@api.post("/auth/bootstrap", status_code=201, tags=["auth"])
def bootstrap(payload: UserCreate, request: Request, db: Session = Depends(get_db)) -> dict:
    count = db.query(func.count(User.id)).scalar() or 0
    if count > 0:
        raise HTTPException(
            status_code=409,
            detail="This workspace is already initialised. Sign in instead.",
        )
    key = f"bootstrap:{_client_ip(request)}"
    login_throttle.check(key)
    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role="admin",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    login_throttle.reset(key)
    token, expires_in = create_access_token(user)
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": expires_in,
        "user": _user_payload(user),
    }


@api.post("/auth/register", status_code=201, tags=["auth"])
def register(payload: UserCreate, request: Request, db: Session = Depends(get_db)) -> dict:
    """Self-service scanner account. Only the bootstrap account is an admin."""

    count = db.query(func.count(User.id)).scalar() or 0
    if count == 0:
        raise HTTPException(
            status_code=409,
            detail="Create the workspace administrator before registering scanners.",
        )

    key = f"register:{_client_ip(request)}"
    login_throttle.check(key)

    email = payload.email.strip().lower()
    if db.query(User).filter(User.email == email).first() is not None:
        raise HTTPException(status_code=409, detail="That email is already registered")

    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role="scanner",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    login_throttle.register(key)
    token, expires_in = create_access_token(user)
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": expires_in,
        "user": _user_payload(user),
    }


@api.post("/auth/login", tags=["auth"])
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> dict:
    key = f"login:{_client_ip(request)}"
    login_throttle.check(key)
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if user is None or not verify_password(payload.password, user.password_hash):
        login_throttle.register(key)
        raise HTTPException(status_code=401, detail="Invalid email or password")
    login_throttle.reset(key)
    token, expires_in = create_access_token(user)
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": expires_in,
        "user": _user_payload(user),
    }


@api.get("/auth/me", tags=["auth"])
def me(user: User = Depends(get_current_user)) -> dict:
    return _user_payload(user)


@api.get("/auth/api-keys", tags=["auth"])
def list_api_keys(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[dict]:
    keys = (
        db.query(ApiKey)
        .filter(ApiKey.user_id == user.id)
        .order_by(ApiKey.created_at.desc())
        .all()
    )
    return [
        {
            "id": key.id,
            "name": key.name,
            "prefix": key.prefix,
            "created_at": iso(key.created_at),
            "last_used_at": iso(key.last_used_at),
        }
        for key in keys
    ]


@api.post("/auth/api-keys", status_code=201, tags=["auth"])
def create_api_key(
    payload: ApiKeyCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    plaintext, token_hash, prefix = generate_api_key()
    key = ApiKey(user_id=user.id, name=payload.name.strip() or "default", prefix=prefix, token_hash=token_hash)
    db.add(key)
    db.commit()
    db.refresh(key)
    return {
        "id": key.id,
        "name": key.name,
        "prefix": key.prefix,
        "created_at": iso(key.created_at),
        "token": plaintext,
        "note": "This token is shown once. Store it in your CI secret store.",
    }


@api.delete("/auth/api-keys/{key_id}", status_code=204, response_class=Response, tags=["auth"])
def delete_api_key(
    key_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    key = db.query(ApiKey).filter(ApiKey.id == key_id, ApiKey.user_id == user.id).first()
    if key is None:
        raise HTTPException(status_code=404, detail="API key not found")
    db.delete(key)
    db.commit()
    return Response(status_code=204)


# --------------------------------------------------------------------------- #
# Sites
# --------------------------------------------------------------------------- #
@api.get("/sites", tags=["sites"])
def list_sites(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict]:
    sites = (
        db.query(Site)
        .filter(Site.user_id == user.id)
        .order_by(Site.created_at.asc())
        .all()
    )
    return [services.site_to_dict(db, site) for site in sites]


@api.post("/sites", status_code=201, tags=["sites"])
def add_site(
    payload: SiteCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        site = services.create_site(db, user, payload.url, payload.label)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "site": services.site_to_dict(db, site),
        "verification": verification_instructions(site),
    }


@api.post("/sites/lab", status_code=201, tags=["sites"])
def add_lab_sites(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> dict:
    sites = services.create_lab_sites(db, user)
    return {
        "sites": [services.site_to_dict(db, site) for site in sites],
        "note": "Local lab targets are pre-verified. Start the Docker lab before scanning.",
    }


@api.get("/sites/{site_id}", tags=["sites"])
def get_site(
    site_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    site = _owned_site(db, user, site_id)
    return {
        "site": services.site_to_dict(db, site),
        "verification": verification_instructions(site),
    }


@api.patch("/sites/{site_id}", tags=["sites"])
def update_site(
    site_id: int,
    payload: SiteUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    site = _owned_site(db, user, site_id)
    site.label = payload.label.strip()
    db.commit()
    db.refresh(site)
    return {"site": services.site_to_dict(db, site)}


@api.delete("/sites/{site_id}", status_code=204, response_class=Response, tags=["sites"])
def delete_site(
    site_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    site = _owned_site(db, user, site_id)
    db.delete(site)
    db.commit()
    return Response(status_code=204)


@api.get("/sites/{site_id}/instructions", tags=["sites"])
def site_instructions(
    site_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    site = _owned_site(db, user, site_id)
    return verification_instructions(site)


@api.post("/sites/{site_id}/verify", tags=["sites"])
def verify_site(
    site_id: int,
    payload: VerifyRequest | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    site = _owned_site(db, user, site_id)
    method = payload.method if payload else "auto"
    result = verification.verify_site(site, method)
    if result["verified"]:
        site.verified = True
        site.verified_at = utcnow()
        site.verification_method = result["method"]
        db.commit()
        db.refresh(site)
    return {
        "verified": result["verified"],
        "method": result["method"],
        "message": result["message"],
        "checks": result["checks"],
        "site": services.site_to_dict(db, site),
        "verification": verification_instructions(site),
    }


@api.get("/sites/{site_id}/scans", tags=["scans"])
def list_site_scans(
    site_id: int,
    limit: int = Query(default=50, ge=1, le=200),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    _owned_site(db, user, site_id)
    scans = (
        db.query(Scan)
        .filter(Scan.site_id == site_id)
        .order_by(Scan.created_at.desc(), Scan.id.desc())
        .limit(limit)
        .all()
    )
    return [services.scan_to_dict(scan, include_findings=False) for scan in scans]


@api.get("/sites/{site_id}/latest", tags=["scans"])
def latest_site_scan(
    site_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    sites = _owned_site(db, user, site_id)
    scan = services.get_latest_scan(db, sites.id)
    if scan is None:
        raise HTTPException(status_code=404, detail="No scans recorded for this site")
    return {"scan": services.scan_to_dict(scan)}


# --------------------------------------------------------------------------- #
# Scans
# --------------------------------------------------------------------------- #
@api.post("/scans", status_code=201, tags=["scans"])
def create_scan(
    payload: ScanRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    site = _owned_site(db, user, payload.site_id)
    if not (site.verified or site.is_local):
        raise _unverified_response(site)
    try:
        scan = services.run_site_scan(db, site, trigger=payload.trigger)
    except services.ScanBusyError as exc:
        raise HTTPException(status_code=409, detail="A scan is already running for this site") from exc
    return services.scan_to_dict(scan)


@api.post("/scans/run-all", tags=["scans"])
def run_all_scans(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> dict:
    scans, skipped = services.scan_user_sites(db, user, trigger="manual")
    return {
        "scanned": len(scans),
        "skipped": skipped,
        "scans": [services.scan_to_dict(scan, include_findings=False) for scan in scans],
    }


@api.get("/scans/{scan_id}", tags=["scans"])
def get_scan(
    scan_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    scan, _site = _owned_scan(db, user, scan_id)
    return services.scan_to_dict(scan)


# --------------------------------------------------------------------------- #
# Dashboard
# --------------------------------------------------------------------------- #
@api.get("/dashboard/summary", tags=["dashboard"])
def dashboard_summary(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> dict:
    return services.dashboard_summary(db, user.id)


# --------------------------------------------------------------------------- #
# Reports
# --------------------------------------------------------------------------- #
@api.get("/reports/scan/{scan_id}", tags=["reports"])
def report_for_scan(
    scan_id: int,
    format: str = Query(default="json", pattern="^(json|html)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    scan, site = _owned_scan(db, user, scan_id)
    payload = services.build_report(db, site, scan, user)
    if format == "html":
        return HTMLResponse(content=report_renderer.render_report_html(payload))
    return JSONResponse(content=payload)


@api.get("/reports/{site_id}", tags=["reports"])
def report_for_site(
    site_id: int,
    format: str = Query(default="json", pattern="^(json|html)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    site = _owned_site(db, user, site_id)
    scan = services.get_latest_scan(db, site.id)
    if scan is None:
        raise HTTPException(status_code=404, detail="No scans recorded for this site")
    payload = services.build_report(db, site, scan, user)
    if format == "html":
        return HTMLResponse(content=report_renderer.render_report_html(payload))
    return JSONResponse(content=payload)


app.include_router(api)


# --------------------------------------------------------------------------- #
# Administrator-only API reference
# --------------------------------------------------------------------------- #
def _docs_admin(token: str, db: Session) -> User | None:
    if not token:
        return None
    try:
        payload = decode_scope_token(token, "docs")
        user_id = int(payload.get("sub", "0"))
    except (jwt.PyJWTError, TypeError, ValueError):
        return None
    user = db.get(User, user_id)
    if user is None or not user.is_admin:
        return None
    return user


@app.get("/api/openapi.json", include_in_schema=False)
def administrator_openapi(
    token: str = Query(default=""), db: Session = Depends(get_db)
) -> JSONResponse:
    if _docs_admin(token, db) is None:
        raise HTTPException(status_code=404, detail="Not found")
    response = JSONResponse(content=app.openapi())
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/api/docs", include_in_schema=False)
def administrator_docs(
    token: str = Query(default=""), db: Session = Depends(get_db)
) -> HTMLResponse:
    if _docs_admin(token, db) is None:
        raise HTTPException(status_code=404, detail="Not found")
    title = f"{branding.get_branding(db)['app_name']} API reference"
    response = get_swagger_ui_html(
        openapi_url=f"/api/openapi.json?token={quote(token)}",
        title=title,
        swagger_favicon_url="/favicon.svg",
    )
    response.headers["Cache-Control"] = "no-store"
    return response


# --------------------------------------------------------------------------- #
# SPA hosting
# --------------------------------------------------------------------------- #
def _resolve_static_dir() -> Path | None:
    candidates = []
    if settings.static_dir:
        candidates.append(Path(settings.static_dir))
    candidates.append(Path(__file__).resolve().parent.parent / "static")
    candidates.append(Path.cwd() / "frontend" / "dist")
    for candidate in candidates:
        if candidate.is_dir() and (candidate / "index.html").is_file():
            return candidate
    return None


STATIC_DIR = _resolve_static_dir()
if STATIC_DIR is not None:
    assets_dir = STATIC_DIR / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")
    logger.info("Serving SPA from %s", STATIC_DIR)

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = (STATIC_DIR / full_path).resolve()
        try:
            candidate.relative_to(STATIC_DIR.resolve())
        except ValueError:
            raise HTTPException(status_code=404, detail="Not found") from None
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(STATIC_DIR / "index.html")
else:

    @app.get("/", include_in_schema=False)
    def root() -> dict:
        return {
            "app": settings.app_name,
            "version": settings.version,
            "message": "API is running. Build the frontend (npm run build) to serve the UI.",
            "docs": "/api/docs",
            "health": "/api/health",
        }
