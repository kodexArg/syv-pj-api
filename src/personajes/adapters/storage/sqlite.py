"""Durable local `CharacterRepository` backed by SQLite via aiosqlite (ADR-007).

The character sheet is stored as a JSON blob keyed by slug — the domain entity
is the SSOT of shape, and querying is only ever by slug or by seed. Cloudflare D1
*is* SQLite, so this schema and these queries transfer ≈ 1:1 to the future D1
adapter (still deferred by ADR-005). The domain never imports aiosqlite; this is
an edge adapter behind `ports/storage.py`.

"""

from __future__ import annotations

import asyncio
import json
from dataclasses import asdict
from pathlib import Path

import aiosqlite

from ...domain.entities import Appearance, Attributes, Character, Identity, Metadata, Milestone

_CREATE_CHARACTERS = """
CREATE TABLE IF NOT EXISTS characters (
    slug TEXT PRIMARY KEY,
    data TEXT NOT NULL
)
"""

_CREATE_SEED_INDEX = """
CREATE TABLE IF NOT EXISTS seed_index (
    semilla TEXT NOT NULL,
    faccion TEXT NOT NULL,
    rango   TEXT NOT NULL,
    slug    TEXT NOT NULL,
    PRIMARY KEY (semilla, faccion, rango)
)
"""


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


class SqliteCharacterRepository:
    """A durable `CharacterRepository` over a local SQLite file."""

    def __init__(self, path: str) -> None:
        self._path = path
        if path != ":memory:":
            Path(path).expanduser().parent.mkdir(parents=True, exist_ok=True)
        self._db: aiosqlite.Connection | None = None
        self._lock = asyncio.Lock()

    async def _conn(self) -> aiosqlite.Connection:
        if self._db is None:
            async with self._lock:
                if self._db is None:
                    db = await aiosqlite.connect(self._path)
                    await db.execute(_CREATE_CHARACTERS)
                    await db.execute(_CREATE_SEED_INDEX)
                    await db.commit()
                    self._db = db
        return self._db

    async def close(self) -> None:
        if self._db is not None:
            await self._db.close()
            self._db = None

    async def get(self, slug: str) -> Character | None:
        db = await self._conn()
        async with db.execute("SELECT data FROM characters WHERE slug = ?", (slug,)) as cur:
            row = await cur.fetchone()
        return _decode(row[0]) if row else None

    async def save(self, character: Character) -> None:
        if character.identity.slug is None:
            raise ValueError("cannot persist a character without a slug")
        db = await self._conn()
        await db.execute(
            "INSERT OR REPLACE INTO characters (slug, data) VALUES (?, ?)",
            (character.identity.slug, _encode(character)),
        )
        await db.commit()

    async def has_slug(self, slug: str) -> bool:
        db = await self._conn()
        async with db.execute("SELECT 1 FROM characters WHERE slug = ?", (slug,)) as cur:
            return await cur.fetchone() is not None

    async def tagged(self, category: str) -> list[Character]:
        db = await self._conn()
        async with db.execute(
            "SELECT data FROM characters WHERE EXISTS "
            "(SELECT 1 FROM json_each(characters.data, '$.tags') WHERE json_each.value LIKE ?)",
            (_like_prefix(category),),
        ) as cur:
            rows = await cur.fetchall()
        return [c for c in (_decode(row[0]) for row in rows) if _has_category(c, category)]

    async def find_by_seed(self, semilla: str, faccion: str | None, rango: str | None) -> Character | None:
        f, r = _norm(faccion, rango)
        db = await self._conn()
        async with db.execute(
            "SELECT slug FROM seed_index WHERE semilla = ? AND faccion = ? AND rango = ?",
            (semilla, f, r),
        ) as cur:
            row = await cur.fetchone()
        return await self.get(row[0]) if row else None

    async def remember_seed(self, semilla: str, faccion: str | None, rango: str | None, slug: str) -> None:
        f, r = _norm(faccion, rango)
        db = await self._conn()
        await db.execute(
            "INSERT OR REPLACE INTO seed_index (semilla, faccion, rango, slug) VALUES (?, ?, ?, ?)",
            (semilla, f, r, slug),
        )
        await db.commit()
