"""In-memory `CharacterRepository` for local dev and tests.

Process-local; nothing survives a restart. This is the development seam behind
the storage port — the deferred Cloudflare adapter (D1/KV/DO) replaces it later
without the domain noticing (ADR-005/006).

Vault: #syv/pj/model · [[MODEL]]
"""

from __future__ import annotations

from ...domain.entities import Character


def _seed_key(semilla: str, faccion: str | None, rango: str | None) -> tuple:
    return (semilla, faccion or "", rango or "")


class InMemoryCharacterRepository:
    """A `CharacterRepository` backed by plain dicts."""

    def __init__(self) -> None:
        self._by_slug: dict[str, Character] = {}
        self._seed_index: dict[tuple, str] = {}

    def get(self, slug: str) -> Character | None:
        return self._by_slug.get(slug)

    def save(self, character: Character) -> None:
        if character.identity.slug is None:
            raise ValueError("cannot persist a character without a slug")
        self._by_slug[character.identity.slug] = character

    def has_slug(self, slug: str) -> bool:
        return slug in self._by_slug

    def find_by_seed(self, semilla: str, faccion: str | None, rango: str | None) -> Character | None:
        slug = self._seed_index.get(_seed_key(semilla, faccion, rango))
        return self._by_slug.get(slug) if slug else None

    def remember_seed(self, semilla: str, faccion: str | None, rango: str | None, slug: str) -> None:
        self._seed_index[_seed_key(semilla, faccion, rango)] = slug
