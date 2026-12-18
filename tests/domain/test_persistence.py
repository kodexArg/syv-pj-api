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
        tags=["faccion/confederados", "rango/recluta"],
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
    assert by_slug.tags == ["faccion/confederados", "rango/recluta"]
    assert by_seed is not None and by_seed.identity.slug == "ABCD1234"
    assert taken is True


def test_tagged_returns_only_characters_of_that_category(tmp_path):
    db = str(tmp_path / "kdx_pj.db")

    async def run():
        repo = SqliteCharacterRepository(db)
        seated = _character("SEAT0001")
        seated.tags.append("cadena_de_mando/17")
        decoy = _character("DECO0001")
        decoy.tags.append("cadenaXdeXmando/3")  # `_` is a LIKE wildcard; must not match
        await repo.save(seated)
        await repo.save(decoy)
        await repo.save(_character("NONE0001"))
        found = await repo.tagged("cadena_de_mando")
        await repo.close()
        return found

    assert [c.identity.slug for c in asyncio.run(run())] == ["SEAT0001"]


def test_squads_and_all_survive_reinstantiation(tmp_path):
    from personajes.domain.entities import Metadata, Post, Squad

    db = str(tmp_path / "kdx_pj.db")
    squad = Squad(
        slug="SQAD0001",
        name="Primera",
        army="rojo",
        metadata=Metadata(creado_en="2026-12-18T00:00:00Z"),
        constraints={"tags": ["uniforme/torso/camisa"]},
        posts=[Post(order=1, name="Jefe", rank="cabo", character="ABCD1234")],
    )

    async def write():
        repo = SqliteCharacterRepository(db)
        await repo.save(_character("ABCD1234"))
        await repo.save_squad(squad)
        await repo.close()

    async def read():
        repo = SqliteCharacterRepository(db)
        out = (await repo.get_squad("SQAD0001"), await repo.squads(), await repo.all(), await repo.has_slug("SQAD0001"))
        await repo.delete_squad("SQAD0001")
        gone = await repo.get_squad("SQAD0001")
        await repo.close()
        return out, gone

    asyncio.run(write())
    (got, listed, everyone, taken), gone = asyncio.run(read())
    assert got == squad and listed == [squad]
    assert [c.identity.slug for c in everyone] == ["ABCD1234"]
    assert taken is True and gone is None
