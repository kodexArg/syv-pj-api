"""In-memory `CharacterRepository` + `SquadRepository` for tests.

Process-local; nothing survives a restart. Async to match the ports (ADR-007);
reads return deep copies so callers cannot mutate stored state by aliasing —
matching how a durable backend (SQLite/D1) deserializes a fresh entity.

"""

from __future__ import annotations

from copy import deepcopy

from ...domain.entities import Character, Squad


def _seed_key(semilla: str, faccion: str | None, rango: str | None) -> tuple:
    return (semilla, faccion or "", rango or "")


class InMemoryCharacterRepository:
    """Repositories backed by plain dicts."""

    def __init__(self) -> None:
        self._by_slug: dict[str, Character] = {}
        self._seed_index: dict[tuple, str] = {}
        self._squads: dict[str, Squad] = {}

    async def get(self, slug: str) -> Character | None:
        stored = self._by_slug.get(slug)
        return deepcopy(stored) if stored is not None else None

    async def save(self, character: Character) -> None:
        if character.identity.slug is None:
            raise ValueError("cannot persist a character without a slug")
        self._by_slug[character.identity.slug] = deepcopy(character)

    async def has_slug(self, slug: str) -> bool:
        return slug in self._by_slug or slug in self._squads

    async def all(self) -> list[Character]:
        return [deepcopy(c) for c in self._by_slug.values()]

    async def tagged(self, category: str) -> list[Character]:
        prefix = category + "/"
        return [deepcopy(c) for c in self._by_slug.values() if any(t.startswith(prefix) for t in c.tags)]

    async def find_by_seed(self, semilla: str, faccion: str | None, rango: str | None) -> Character | None:
        slug = self._seed_index.get(_seed_key(semilla, faccion, rango))
        return await self.get(slug) if slug else None

    async def remember_seed(self, semilla: str, faccion: str | None, rango: str | None, slug: str) -> None:
        self._seed_index[_seed_key(semilla, faccion, rango)] = slug

    async def get_squad(self, slug: str) -> Squad | None:
        stored = self._squads.get(slug)
        return deepcopy(stored) if stored is not None else None

    async def save_squad(self, squad: Squad) -> None:
        self._squads[squad.slug] = deepcopy(squad)

    async def delete_squad(self, slug: str) -> None:
        self._squads.pop(slug, None)

    async def squads(self) -> list[Squad]:
        return [deepcopy(s) for s in self._squads.values()]
