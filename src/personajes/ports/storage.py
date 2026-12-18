"""The persistence port — where canonized characters live.

Deferred tech (D1/KV/Durable Objects) sits behind this seam (ADR-005/006). The
in-memory adapter serves tests; the SQLite adapter (aiosqlite) is the durable
local dev backend (ADR-007). The port is **async**: every durable backend is
async I/O, so the seam is aligned with reality and ADR-001.

"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from ..domain.entities import Character


@runtime_checkable
class CharacterRepository(Protocol):
    """Stores and retrieves canonical characters keyed by their opaque slug."""

    async def get(self, slug: str) -> Character | None:
        """The canonical sheet for `slug`, or None if it does not exist."""

    async def save(self, character: Character) -> None:
        """Persist (insert or replace) a canonical character."""

    async def has_slug(self, slug: str) -> bool:
        """Whether a slug is already taken (collision check on canonization)."""

    async def tagged(self, category: str) -> list[Character]:
        """Every canonical character carrying at least one tag of `category`."""

    async def find_by_seed(self, semilla: str, faccion: str | None, rango: str | None) -> Character | None:
        """Idempotency lookup: the canonical character for `(semilla, faccion, rango)`."""

    async def remember_seed(self, semilla: str, faccion: str | None, rango: str | None, slug: str) -> None:
        """Record the `(semilla, faccion, rango) -> slug` mapping for idempotency."""
