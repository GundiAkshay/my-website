"""Role model and administrator-only primitives."""

from __future__ import annotations

import jwt
import pytest
from fastapi import HTTPException

from backend.models import User
from backend.security import create_scope_token, decode_scope_token, require_admin


def _user(role: str) -> User:
    return User(id=1, email="a@example.com", password_hash="x", full_name="A", role=role)


def test_is_admin_property():
    assert _user("admin").is_admin is True
    assert _user("scanner").is_admin is False


def test_require_admin_allows_admin():
    admin = _user("admin")
    assert require_admin(admin) is admin


def test_require_admin_blocks_scanner():
    with pytest.raises(HTTPException) as excinfo:
        require_admin(_user("scanner"))
    assert excinfo.value.status_code == 403


def test_scope_token_round_trip():
    token, expires_in = create_scope_token(_user("admin"), "docs", minutes=5)
    assert expires_in == 300
    payload = decode_scope_token(token, "docs")
    assert payload["type"] == "scope"
    assert payload["scope"] == "docs"
    assert payload["sub"] == "1"


def test_scope_token_rejects_other_scope():
    token, _ = create_scope_token(_user("admin"), "docs")
    with pytest.raises(jwt.PyJWTError):
        decode_scope_token(token, "other")
