"""The persistence port — where canonized characters live.

Deferred tech (D1/KV/Durable Objects) sits behind this seam (ADR-005/006). The
in-memory adapter implements it for local dev and tests; a Cloudflare adapter
arrives later without touching the domain.

Vault: #syv/pj/model · [[MODEL]]
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from ..domain.entities import Character


@runtime_checkable
class CharacterRepository(Protocol):
    """Stores and retrieves canonical characters keyed by their opaque slug."""

    def get(self, slug: str) -> Character | None:
        """The canonical sheet for `slug`, or None if it does not exist."""

    def save(self, character: Character) -> None:
        """Persist (insert or replace) a canonical character."""

    def has_slug(self, slug: str) -> bool:
        """Whether a slug is already taken (collision check on canonization)."""

    def find_by_seed(self, semilla: str, faccion: str | None, rango: str | None) -> Character | None:
        """Idempotency lookup: the canonical character for `(semilla, faccion, rango)`."""

    def remember_seed(self, semilla: str, faccion: str | None, rango: str | None, slug: str) -> None:
        """Record the `(semilla, faccion, rango) -> slug` mapping for idempotency."""
