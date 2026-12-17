"""SQLAlchemy engine, session factory and schema bootstrap."""

from __future__ import annotations

import logging
import os
from pathlib import Path

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

from backend.config import settings

logger = logging.getLogger("websentinel.database")

connect_args: dict = {}
if settings.database_url.startswith("sqlite"):
    connect_args["check_same_thread"] = False

    # Materialise the parent directory for file backed databases.
    prefix = "sqlite:///"
    if settings.database_url.startswith(prefix):
        raw_path = settings.database_url[len(prefix) :]
        if raw_path and raw_path != ":memory:":
            Path(os.path.dirname(os.path.abspath(raw_path))).mkdir(parents=True, exist_ok=True)

if settings.database_url.startswith("postgresql+psycopg"):
    connect_args["prepare_threshold"] = None

engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    pool_pre_ping=True,
    future=True,
)

if settings.database_url.startswith("sqlite"):

    @event.listens_for(engine, "connect")
    def _sqlite_pragmas(dbapi_connection, _connection_record):  # pragma: no cover - infra
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
Base = declarative_base()


def get_db():
    """FastAPI dependency yielding a scoped session."""

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _ensure_user_roles() -> None:
    """Add the role column to older databases and keep exactly one admin.

    ``create_all`` never alters existing tables, so deployments created before
    roles existed need a small in-place migration. The earliest account becomes
    the administrator; every other account is a scanner.
    """

    from backend import models

    inspector = inspect(engine)
    if "users" not in inspector.get_table_names():
        return

    columns = {column["name"] for column in inspector.get_columns("users")}
    if "role" not in columns:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "ALTER TABLE users ADD COLUMN role VARCHAR(16) "
                    "NOT NULL DEFAULT 'scanner'"
                )
            )
        logger.info("Added users.role to an existing database")

    with SessionLocal() as db:
        users = db.query(models.User).order_by(models.User.id.asc()).all()
        if not users:
            return
        changed = False
        for index, user in enumerate(users):
            desired = "admin" if index == 0 else "scanner"
            if user.role != desired:
                user.role = desired
                changed = True
        if changed:
            db.commit()
            logger.info(
                "Role model normalised: account #%s is the sole administrator",
                users[0].id,
            )


def init_db() -> None:
    # Importing models registers the mappers before create_all runs.
    from backend import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _ensure_user_roles()
    logger.info("Database schema ready at %s", settings.database_url)
