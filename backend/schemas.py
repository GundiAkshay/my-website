"""Pydantic request/response schemas for the public API."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class UserCreate(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=10, max_length=256)
    full_name: str = Field(default="", max_length=120)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        candidate = value.strip().lower()
        local, _, domain = candidate.partition("@")
        if not local or "." not in domain or domain.startswith(".") or domain.endswith("."):
            raise ValueError("A valid email address is required")
        return candidate


class LoginRequest(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    created_at: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


class SiteCreate(BaseModel):
    url: str = Field(min_length=3, max_length=2048)
    label: str = Field(default="", max_length=160)


class SiteUpdate(BaseModel):
    label: str = Field(default="", max_length=160)


class VerifyRequest(BaseModel):
    method: Literal["auto", "dns", "file"] = "auto"


class ScanRequest(BaseModel):
    site_id: int
    trigger: Literal["manual", "cli"] = "manual"


class ApiKeyCreate(BaseModel):
    name: str = Field(default="default", max_length=120)


class BrandingUpdate(BaseModel):
    """Partial update of administrator-editable copy and appearance.

    Text is plain text (escaped at render sites); colours are hex values and
    photos are https URLs or base64 data URLs, validated further in
    ``backend.branding.clean_values``.
    """

    app_name: str | None = Field(default=None, max_length=80)
    tagline: str | None = Field(default=None, max_length=160)
    hero_heading: str | None = Field(default=None, max_length=160)
    hero_subheading: str | None = Field(default=None, max_length=400)
    footer_note: str | None = Field(default=None, max_length=200)
    report_title: str | None = Field(default=None, max_length=80)
    report_subtitle: str | None = Field(default=None, max_length=160)
    report_footer: str | None = Field(default=None, max_length=200)
    email_footer: str | None = Field(default=None, max_length=300)
    login_background_url: str | None = Field(default=None, max_length=1_200_000)
    app_background_url: str | None = Field(default=None, max_length=1_200_000)
    color_accent: str | None = Field(default=None, max_length=16)
    color_background: str | None = Field(default=None, max_length=16)
    color_surface: str | None = Field(default=None, max_length=16)
    color_text: str | None = Field(default=None, max_length=16)
    color_heading: str | None = Field(default=None, max_length=16)


class ApiKeyOut(BaseModel):
    id: int
    name: str
    prefix: str
    created_at: str
    last_used_at: str | None = None


class FindingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    check_id: str
    title: str
    category: str
    severity: str
    description: str
    evidence: str
    fix_nginx: str
    fix_apache: str
    weight: int


class ScanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    site_id: int
    status: str
    score: int
    grade: str
    duration_ms: int
    trigger: str
    error: str | None
    created_at: str
    findings: list[FindingOut] = []


class SiteOut(BaseModel):
    id: int
    url: str
    label: str
    hostname: str
    port: int
    scheme: str
    is_local: bool
    verified: bool
    verified_at: str | None
    verification_method: str | None
    ownership_token: str
    created_at: str
    last_scanned_at: str | None
    latest_score: int | None = None
    latest_grade: str | None = None
    latest_scan_at: str | None = None
    latest_scan_id: int | None = None
    open_critical: int = 0


class DashboardSummary(BaseModel):
    sites_total: int
    sites_verified: int
    sites_pending: int
    average_score: int | None
    critical_total: int
    high_total: int
    scans_last_24h: int
    last_scan_at: str | None


class ReportPayload(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    report_id: str
    generated_at: str
    app_name: str
    app_version: str
    site: dict[str, Any]
    scan: dict[str, Any]
    summary: dict[str, Any]
    methodology: list[dict[str, str]]
    verification: dict[str, Any]
