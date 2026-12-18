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


from ...domain.entities import Character, Squad
from ... import telemetry
from .codec import decode_character as _decode
from .codec import decode_squad
from .codec import encode as _encode

_CREATE_CHARACTERS = (
    "CREATE TABLE IF NOT EXISTS characters ("
    "slug TEXT PRIMARY KEY, data TEXT NOT NULL)"
)
_CREATE_SEED_INDEX = (
    "CREATE TABLE IF NOT EXISTS seed_index ("
    "semilla TEXT NOT NULL, faccion TEXT NOT NULL, rango TEXT NOT NULL, "
    "slug TEXT NOT NULL, PRIMARY KEY (semilla, faccion, rango))"
)


_CREATE_SQUADS = "CREATE TABLE IF NOT EXISTS squads (slug TEXT PRIMARY KEY, data TEXT NOT NULL)"


def _js_list(items: list):
    try:  # Pyodide: D1 `batch` wants a JS array of prepared statements.
        from pyodide.ffi import to_js

        return to_js(items)
    except ImportError:
        return items


async def _q(awaitable):
    """Await one D1 round trip, counted in the request's Server-Timing."""
    async with telemetry.query():
        return await awaitable


def _like_prefix(category: str) -> str:
    """LIKE pattern for `<category>/...` tags. `_` is a LIKE wildcard, so callers re-check the prefix."""
    return category + "/%"


def _has_category(character: Character, category: str) -> bool:
    return any(t.startswith(category + "/") for t in character.tags)


def _norm(faccion: str | None, rango: str | None) -> tuple[str, str]:
    return (faccion or "", rango or "")


# Tables are created once per isolate, not per request: the repo is rebuilt on every
# request (the binding is per-request) and each CREATE is a full round trip to D1.
_SCHEMA_READY = False


class D1CharacterRepository:
    """A durable `CharacterRepository` over a Cloudflare D1 binding (`env.DB`)."""

    def __init__(self, db) -> None:
        # `db` is the JS D1Database binding (env.DB), a Pyodide JsProxy.
        self._db = db
        self._ready = False

    async def _ensure_schema(self) -> None:
        # Create-if-not-exists, idempotent; once per isolate, in a single D1 batch.
        global _SCHEMA_READY
        if self._ready or _SCHEMA_READY:
            return
        statements = [self._db.prepare(sql) for sql in (_CREATE_CHARACTERS, _CREATE_SEED_INDEX, _CREATE_SQUADS)]
        await _q(self._db.batch(_js_list(statements)))
        self._ready = _SCHEMA_READY = True

    async def get(self, slug: str) -> Character | None:
        await self._ensure_schema()
        row = await _q(self._db.prepare(
            "SELECT data FROM characters WHERE slug = ?"
        ).bind(slug).first())
        if row is None:
            return None
        return _decode(row["data"])

    async def save(self, character: Character) -> None:
        if character.identity.slug is None:
            raise ValueError("cannot persist a character without a slug")
        await self._ensure_schema()
        await _q(self._db.prepare(
            "INSERT OR REPLACE INTO characters (slug, data) VALUES (?, ?)"
        ).bind(character.identity.slug, _encode(character)).run())

    async def has_slug(self, slug: str) -> bool:
        await self._ensure_schema()
        row = await _q(self._db.prepare(
            "SELECT 1 FROM characters WHERE slug = ? UNION SELECT 1 FROM squads WHERE slug = ?"
        ).bind(slug, slug).first())
        return row is not None

    async def all(self) -> list[Character]:
        await self._ensure_schema()
        result = await _q(self._db.prepare("SELECT data FROM characters").all())
        return [_decode(row["data"]) for row in result.results]

    async def get_squad(self, slug: str) -> Squad | None:
        await self._ensure_schema()
        row = await _q(self._db.prepare("SELECT data FROM squads WHERE slug = ?").bind(slug).first())
        return None if row is None else decode_squad(row["data"])

    async def save_squad(self, squad: Squad) -> None:
        await self._ensure_schema()
        await _q(self._db.prepare(
            "INSERT OR REPLACE INTO squads (slug, data) VALUES (?, ?)"
        ).bind(squad.slug, _encode(squad)).run())

    async def delete_squad(self, slug: str) -> None:
        await self._ensure_schema()
        await _q(self._db.prepare("DELETE FROM squads WHERE slug = ?").bind(slug).run())

    async def squads(self) -> list[Squad]:
        await self._ensure_schema()
        result = await _q(self._db.prepare("SELECT data FROM squads").all())
        return [decode_squad(row["data"]) for row in result.results]

    async def tagged(self, category: str) -> list[Character]:
        await self._ensure_schema()
        result = await _q(self._db.prepare(
            "SELECT data FROM characters WHERE EXISTS "
            "(SELECT 1 FROM json_each(characters.data, '$.tags') WHERE json_each.value LIKE ?)"
        ).bind(_like_prefix(category)).all())
        return [c for c in (_decode(row["data"]) for row in result.results) if _has_category(c, category)]

    async def find_by_seed(self, semilla: str, faccion: str | None, rango: str | None) -> Character | None:
        f, r = _norm(faccion, rango)
        await self._ensure_schema()
        row = await _q(self._db.prepare(
            "SELECT slug FROM seed_index WHERE semilla = ? AND faccion = ? AND rango = ?"
        ).bind(semilla, f, r).first())
        if row is None:
            return None
        return await self.get(row["slug"])

    async def remember_seed(self, semilla: str, faccion: str | None, rango: str | None, slug: str) -> None:
        f, r = _norm(faccion, rango)
        await self._ensure_schema()
        await _q(self._db.prepare(
            "INSERT OR REPLACE INTO seed_index (semilla, faccion, rango, slug) VALUES (?, ?, ?, ?)"
        ).bind(semilla, f, r, slug).run())
