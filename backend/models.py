"""Database models.

The model graph is intentionally small:

    User 1--N Site 1--N Scan 1--N Finding
    User 1--N ApiKey

A ``Scan`` keeps the full raw observation payload so findings can be
re-evaluated later without touching the target again.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from backend.database import Base
from backend.utils import utcnow


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String(320), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(120), nullable=False, default="")
    #: ``admin`` (exactly one, the first account) or ``scanner``.
    role = Column(String(16), nullable=False, default="scanner", server_default="scanner")
    created_at = Column(DateTime, nullable=False, default=utcnow)

    sites = relationship("Site", back_populates="user", cascade="all, delete-orphan")
    api_keys = relationship("ApiKey", back_populates="user", cascade="all, delete-orphan")

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def first_name(self) -> str:
        return (self.full_name or self.email).split("@")[0]


class ApiKey(Base):
    """Hashed API key for CI/CD and CLI usage."""

    __tablename__ = "api_keys"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(120), nullable=False, default="default")
    prefix = Column(String(12), nullable=False)
    token_hash = Column(String(64), unique=True, nullable=False, index=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    last_used_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="api_keys")


class AppSetting(Base):
    """Key/value store for administrator-editable branding and report copy."""

    __tablename__ = "app_settings"

    key = Column(String(64), primary_key=True)
    value = Column(Text, nullable=False, default="")


class Site(Base):
    __tablename__ = "sites"
    __table_args__ = (UniqueConstraint("user_id", "url", name="uq_site_user_url"),)

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    url = Column(String(2048), nullable=False)
    label = Column(String(160), nullable=False, default="")
    hostname = Column(String(255), nullable=False, index=True)
    port = Column(Integer, nullable=False, default=443)
    scheme = Column(String(8), nullable=False, default="https")
    is_local = Column(Boolean, nullable=False, default=False)

    ownership_token = Column(String(80), unique=True, nullable=False)
    verified = Column(Boolean, nullable=False, default=False)
    verified_at = Column(DateTime, nullable=True)
    verification_method = Column(String(16), nullable=True)

    created_at = Column(DateTime, nullable=False, default=utcnow)
    last_scanned_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="sites")
    scans = relationship(
        "Scan",
        back_populates="site",
        cascade="all, delete-orphan",
        order_by="Scan.created_at.desc()",
    )

    @property
    def display_name(self) -> str:
        return self.label or self.hostname


class Scan(Base):
    __tablename__ = "scans"
    __table_args__ = (Index("ix_scans_site_created", "site_id", "created_at"),)

    id = Column(Integer, primary_key=True)
    site_id = Column(Integer, ForeignKey("sites.id", ondelete="CASCADE"), nullable=False)
    status = Column(String(24), nullable=False, default="completed")  # completed | failed
    score = Column(Integer, nullable=False, default=0)
    grade = Column(String(2), nullable=False, default="F")
    duration_ms = Column(Integer, nullable=False, default=0)
    trigger = Column(String(16), nullable=False, default="manual")  # manual | scheduled | cli
    error = Column(Text, nullable=True)
    raw_data = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime, nullable=False, default=utcnow, index=True)

    site = relationship("Site", back_populates="scans")
    findings = relationship(
        "Finding",
        back_populates="scan",
        cascade="all, delete-orphan",
        order_by="Finding.id.asc()",
    )


class Finding(Base):
    __tablename__ = "findings"
    __table_args__ = (Index("ix_findings_scan_severity", "scan_id", "severity"),)

    id = Column(Integer, primary_key=True)
    scan_id = Column(Integer, ForeignKey("scans.id", ondelete="CASCADE"), nullable=False)
    check_id = Column(String(80), nullable=False)
    title = Column(String(200), nullable=False)
    category = Column(String(40), nullable=False)
    severity = Column(String(12), nullable=False)  # critical | high | medium | low | info
    description = Column(Text, nullable=False, default="")
    evidence = Column(Text, nullable=False, default="")
    fix_nginx = Column(Text, nullable=False, default="")
    fix_apache = Column(Text, nullable=False, default="")
    weight = Column(Integer, nullable=False, default=0)

    scan = relationship("Scan", back_populates="findings")
