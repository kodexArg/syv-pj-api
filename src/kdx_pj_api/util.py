"""Small server-side utilities: timestamps and opaque plate generation.

These are edge concerns (a character only gets a plate and a canonization stamp
when persisted), kept out of the pure domain.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timezone

_PLATE_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


def now_iso() -> str:
    """Current UTC timestamp, ISO-8601."""
    return datetime.now(timezone.utc).isoformat()


def new_plate() -> str:
    """A random opaque plate `^[A-Z0-9]{8}$` (collision check is the caller's job)."""
    return "".join(secrets.choice(_PLATE_ALPHABET) for _ in range(8))
