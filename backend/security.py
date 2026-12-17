"""Password hashing, JWT issuing and request authentication."""

from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
import threading
import time

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from backend.config import settings
from backend.database import get_db
from backend.models import ApiKey, User
from backend.utils import utcnow

logger = logging.getLogger("websentinel.security")

_SCRYPT_N = 2**14
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_DKLEN = 32

API_KEY_PREFIX = "ws_"
bearer_scheme = HTTPBearer(auto_error=False)


# --------------------------------------------------------------------------- #
# Passwords
# --------------------------------------------------------------------------- #
def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=_SCRYPT_DKLEN,
    )
    return f"scrypt${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        scheme, n, r, p, salt_hex, digest_hex = encoded.split("$")
        if scheme != "scrypt":
            return False
        digest = hashlib.scrypt(
            password.encode("utf-8"),
            salt=bytes.fromhex(salt_hex),
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(bytes.fromhex(digest_hex)),
        )
        return hmac.compare_digest(digest, bytes.fromhex(digest_hex))
    except (ValueError, TypeError):
        return False


# --------------------------------------------------------------------------- #
# Tokens
# --------------------------------------------------------------------------- #
def create_access_token(user: User) -> tuple[str, int]:
    expires_in = settings.jwt_expires_minutes * 60
    now = int(time.time())
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "type": "access",
        "iat": now,
        "exp": now + expires_in,
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, expires_in


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])


def create_scope_token(user: User, scope: str, minutes: int = 5) -> tuple[str, int]:
    """Short-lived token for a single privileged view (currently API docs).

    Issue it only after authenticating an administrator; it is not accepted as
    a normal API credential because ``get_current_user`` requires type=access.
    """

    expires_in = minutes * 60
    now = int(time.time())
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "type": "scope",
        "scope": scope,
        "iat": now,
        "exp": now + expires_in,
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, expires_in


def decode_scope_token(token: str, scope: str) -> dict:
    payload = decode_access_token(token)
    if payload.get("type") != "scope" or payload.get("scope") != scope:
        raise jwt.InvalidTokenError("Token scope does not match")
    return payload


def generate_api_key() -> tuple[str, str, str]:
    """Return ``(plaintext, hash, prefix)``. Only the hash is persisted."""

    plaintext = f"{API_KEY_PREFIX}{secrets.token_urlsafe(32)}"
    return plaintext, hashlib.sha256(plaintext.encode("utf-8")).hexdigest(), plaintext[:10]


# --------------------------------------------------------------------------- #
# Authentication dependency
# --------------------------------------------------------------------------- #
def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials.strip()
    if not token:
        raise HTTPException(status_code=401, detail="Empty bearer token")

    if token.startswith(API_KEY_PREFIX):
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        api_key = db.query(ApiKey).filter(ApiKey.token_hash == token_hash).first()
        if api_key is None:
            raise HTTPException(status_code=401, detail="Invalid API key")
        if api_key.last_used_at is None or (
            utcnow() - api_key.last_used_at
        ).total_seconds() > 3600:
            api_key.last_used_at = utcnow()
            db.commit()
        request.state.auth_method = "api_key"
        return api_key.user

    try:
        payload = decode_access_token(token)
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status_code=401, detail="Session expired") from exc
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid session token") from exc

    if payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Invalid token type")

    try:
        user_id = int(payload.get("sub", "0"))
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=401, detail="Malformed token subject") from exc

    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="Account no longer exists")

    request.state.auth_method = "jwt"
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    """Dependency for administrator-only routes."""

    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access required",
        )
    return user


# --------------------------------------------------------------------------- #
# Login throttling (per-process, best effort)
# --------------------------------------------------------------------------- #
class LoginThrottle:
    def __init__(self, max_attempts: int = 10, window_seconds: int = 300):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._hits: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            hits = [t for t in self._hits.get(key, []) if now - t < self.window_seconds]
            self._hits[key] = hits
            if len(hits) >= self.max_attempts:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many authentication attempts. Try again later.",
                )

    def register(self, key: str) -> None:
        with self._lock:
            self._hits.setdefault(key, []).append(time.monotonic())

    def reset(self, key: str) -> None:
        with self._lock:
            self._hits.pop(key, None)


login_throttle = LoginThrottle()
