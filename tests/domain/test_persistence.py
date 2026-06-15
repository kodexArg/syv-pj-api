"""SQLite adapter durability (ADR-007): state survives a re-instantiation
pointing at the same DB file — the one property the in-memory repo cannot offer."""

from __future__ import annotations

import asyncio

from personajes.adapters.storage.sqlite import SqliteCharacterRepository
from personajes.domain.entities import Attributes, Character, Identity, Metadata


def _character(slug: str) -> Character:
    return Character(
        identity=Identity(name="Nadia", gender="f", age=30, slug=slug),
        attributes=Attributes(cuerpo=3, mente=4, alma=5),
        metadata=Metadata(creado_en="2026-06-15T00:00:00Z", canonizado_en="2026-06-15T00:00:00Z"),
        tags=["faccion.confederados", "rango.recluta"],
        story="una historia.",
    )


def test_state_survives_reinstantiation(tmp_path):
    db = str(tmp_path / "kdx_pj.db")

    async def write():
        repo = SqliteCharacterRepository(db)
        await repo.save(_character("ABCD1234"))
        await repo.remember_seed("seed-x", "confederados", "recluta", "ABCD1234")
        await repo.close()

    async def read():
        repo = SqliteCharacterRepository(db)  # fresh instance, same file
        by_slug = await repo.get("ABCD1234")
        by_seed = await repo.find_by_seed("seed-x", "confederados", "recluta")
        taken = await repo.has_slug("ABCD1234")
        await repo.close()
        return by_slug, by_seed, taken

    asyncio.run(write())
    by_slug, by_seed, taken = asyncio.run(read())

    assert by_slug is not None and by_slug.identity.slug == "ABCD1234"
    assert by_slug.tags == ["faccion.confederados", "rango.recluta"]
    assert by_seed is not None and by_seed.identity.slug == "ABCD1234"
    assert taken is True
