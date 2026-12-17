"""Test-session defaults.

The application resolves its JWT secret and SQLite location at import time, so
without this the suite would leave a ``.jwt_secret`` and ``data/`` directory in
the working tree. Point both at the system temporary directory instead. Values
already present in the environment win, so CI can override them.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

_TEMP_ROOT = Path(tempfile.gettempdir()) / "websentinel-tests"
_TEMP_ROOT.mkdir(parents=True, exist_ok=True)

os.environ.setdefault("JWT_SECRET", "websentinel-test-only-secret")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{(_TEMP_ROOT / 'tests.db').as_posix()}")
