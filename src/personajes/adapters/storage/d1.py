"""Durable `CharacterRepository` backed by Cloudflare D1 (ADR-009).

D1 *is* SQLite, so this mirrors `sqlite.py` 1:1 — same two tables, same JSON-blob
encoding, same queries. The only difference is the client: instead of `aiosqlite`
we drive the native `env.DB` binding (a JS `D1Database`) through its prepared-
statement API (`prepare().bind().run()/.first()`), all awaitable from Pyodide.

The domain never imports this; it is an edge adapter behind `ports/storage.py`
(ADR-006). Wired in `api/deps.py` only when running on the Worker, where the D1
binding is available per-request via the ASGI scope.

"""

from __future__ import annotations

import json
from dataclasses import asdict

from ...domain.entities import Appearance, Attributes, Character, Identity, Metadata, Milestone

_CREATE_CHARACTERS = (
    "CREATE TABLE IF NOT EXISTS characters ("
    "slug TEXT PRIMARY KEY, data TEXT NOT NULL)"
)
_CREATE_SEED_INDEX = (
    "CREATE TABLE IF NOT EXISTS seed_index ("
    "semilla TEXT NOT NULL, faccion TEXT NOT NULL, rango TEXT NOT NULL, "
    "slug TEXT NOT NULL, PRIMARY KEY (semilla, faccion, rango))"
)


def _encode(character: Character) -> str:
    return json.dumps(asdict(character), ensure_ascii=False)


def _decode(data: str) -> Character:
    d = json.loads(data)
    return Character(
        identity=Identity(**d["identity"]),
        attributes=Attributes(**d["attributes"]),
        metadata=Metadata(**d["metadata"]),
        tags=list(d.get("tags", [])),
        story=d.get("story"),
        history=[Milestone(**m) for m in d.get("history", [])],
        extras=d.get("extras"),
        appearance=Appearance(**d["appearance"]) if d.get("appearance") else None,
    )


def _like_prefix(category: str) -> str:
    """LIKE pattern for `<category>/...` tags. `_` is a LIKE wildcard, so callers re-check the prefix."""
    return category + "/%"


def _has_category(character: Character, category: str) -> bool:
    return any(t.startswith(category + "/") for t in character.tags)


def _norm(faccion: str | None, rango: str | None) -> tuple[str, str]:
    return (faccion or "", rango or "")


class D1CharacterRepository:
    """A durable `CharacterRepository` over a Cloudflare D1 binding (`env.DB`)."""

    def __init__(self, db) -> None:
        # `db` is the JS D1Database binding (env.DB), a Pyodide JsProxy.
        self._db = db
        self._ready = False

    async def _ensure_schema(self) -> None:
        # D1 has no migrations here; create-if-not-exists on first touch is cheap
        # and idempotent (matches the sqlite adapter's connect-time bootstrap).
        if self._ready:
            return
        await self._db.prepare(_CREATE_CHARACTERS).run()
        await self._db.prepare(_CREATE_SEED_INDEX).run()
        self._ready = True

    async def get(self, slug: str) -> Character | None:
        await self._ensure_schema()
        row = await self._db.prepare(
            "SELECT data FROM characters WHERE slug = ?"
        ).bind(slug).first()
        if row is None:
            return None
        return _decode(row["data"])

    async def save(self, character: Character) -> None:
        if character.identity.slug is None:
            raise ValueError("cannot persist a character without a slug")
        await self._ensure_schema()
        await self._db.prepare(
            "INSERT OR REPLACE INTO characters (slug, data) VALUES (?, ?)"
        ).bind(character.identity.slug, _encode(character)).run()

    async def has_slug(self, slug: str) -> bool:
        await self._ensure_schema()
        row = await self._db.prepare(
            "SELECT 1 FROM characters WHERE slug = ?"
        ).bind(slug).first()
        return row is not None

    async def tagged(self, category: str) -> list[Character]:
        await self._ensure_schema()
        result = await self._db.prepare(
            "SELECT data FROM characters WHERE EXISTS "
            "(SELECT 1 FROM json_each(characters.data, '$.tags') WHERE json_each.value LIKE ?)"
        ).bind(_like_prefix(category)).all()
        return [c for c in (_decode(row["data"]) for row in result.results) if _has_category(c, category)]

    async def find_by_seed(self, semilla: str, faccion: str | None, rango: str | None) -> Character | None:
        f, r = _norm(faccion, rango)
        await self._ensure_schema()
        row = await self._db.prepare(
            "SELECT slug FROM seed_index WHERE semilla = ? AND faccion = ? AND rango = ?"
        ).bind(semilla, f, r).first()
        if row is None:
            return None
        return await self.get(row["slug"])

    async def remember_seed(self, semilla: str, faccion: str | None, rango: str | None, slug: str) -> None:
        f, r = _norm(faccion, rango)
        await self._ensure_schema()
        await self._db.prepare(
            "INSERT OR REPLACE INTO seed_index (semilla, faccion, rango, slug) VALUES (?, ?, ?, ?)"
        ).bind(semilla, f, r, slug).run()
