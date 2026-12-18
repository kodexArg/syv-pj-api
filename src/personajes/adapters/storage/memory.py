"""In-memory `CharacterRepository` for tests.

Process-local; nothing survives a restart. Async to match the port (ADR-007);
`get`/`find_by_seed` return deep copies so callers cannot mutate stored state by
aliasing — matching how a durable backend (SQLite/D1) deserializes a fresh sheet.

"""

from __future__ import annotations

from copy import deepcopy

from ...domain.entities import Character


def _seed_key(semilla: str, faccion: str | None, rango: str | None) -> tuple:
    return (semilla, faccion or "", rango or "")


class InMemoryCharacterRepository:
    """A `CharacterRepository` backed by plain dicts."""

    def __init__(self) -> None:
        self._by_slug: dict[str, Character] = {}
        self._seed_index: dict[tuple, str] = {}

    async def get(self, slug: str) -> Character | None:
        stored = self._by_slug.get(slug)
        return deepcopy(stored) if stored is not None else None

    async def save(self, character: Character) -> None:
        if character.identity.slug is None:
            raise ValueError("cannot persist a character without a slug")
        self._by_slug[character.identity.slug] = deepcopy(character)

    async def has_slug(self, slug: str) -> bool:
        return slug in self._by_slug

    async def tagged(self, category: str) -> list[Character]:
        prefix = category + "/"
        return [deepcopy(c) for c in self._by_slug.values() if any(t.startswith(prefix) for t in c.tags)]

    async def find_by_seed(self, semilla: str, faccion: str | None, rango: str | None) -> Character | None:
        slug = self._seed_index.get(_seed_key(semilla, faccion, rango))
        return await self.get(slug) if slug else None

    async def remember_seed(self, semilla: str, faccion: str | None, rango: str | None, slug: str) -> None:
        self._seed_index[_seed_key(semilla, faccion, rango)] = slug
