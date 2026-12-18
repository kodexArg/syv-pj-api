"""The ADR-010 migration dresses old army sheets once, keeps the rest, and is idempotent."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from personajes.adapters.storage.codec import decode_character, encode
from personajes.domain.entities import Attributes, Character, Identity, Metadata

_spec = importlib.util.spec_from_file_location(
    "migrate_uniforme", Path(__file__).resolve().parents[2] / "worker" / "migrate_uniforme.py"
)
migrate_uniforme = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(migrate_uniforme)


def _row(slug: str, tags: list[str], semilla: str | None = "123") -> dict:
    character = Character(
        identity=Identity(name="Ana", gender="femenino", age=30, slug=slug),
        attributes=Attributes(cuerpo=3, mente=3, alma=3),
        metadata=Metadata(creado_en="2026-12-01T00:00:00Z", canonizado_en="2026-12-01T00:00:00Z"),
        tags=tags,
        story="historia",
        extras={"semilla": semilla} if semilla else None,
    )
    return {"slug": slug, "data": encode(character)}


OLD_ARMY = ["faccion/fuerzas_armadas", "rango/sargento", "equipo/vestidura/casco", "cadena_de_mando/17", "piel/clara"]


def test_old_army_sheet_is_dressed_and_loses_drawn_garments():
    (slug, data), = migrate_uniforme.migrate([_row("AAAA0001", OLD_ARMY)])
    tags = decode_character(data).tags
    assert slug == "AAAA0001"
    assert any(t.startswith("uniforme/cabeza/") for t in tags)
    assert "equipo/vestidura/casco" not in tags
    assert {"faccion/fuerzas_armadas", "rango/sargento", "cadena_de_mando/17", "piel/clara"} <= set(tags)
    assert decode_character(data).story == "historia"


def test_other_factions_and_dressed_sheets_are_left_alone_and_rerun_is_empty():
    rows = [_row("AAAA0001", OLD_ARMY), _row("BBBB0002", ["faccion/iglesia", "equipo/vestidura/sotana"])]
    first = migrate_uniforme.migrate(rows)
    assert [s for s, _ in first] == ["AAAA0001"]
    migrated = [{"slug": s, "data": d} for s, d in first] + rows[1:]
    assert migrate_uniforme.migrate(migrated) == []


def test_migration_is_deterministic_and_uses_the_slug_without_seed():
    a = migrate_uniforme.migrate([_row("CCCC0003", OLD_ARMY, semilla=None)])
    b = migrate_uniforme.migrate([_row("CCCC0003", OLD_ARMY, semilla=None)])
    assert a == b and a


def test_sql_escapes_quotes():
    sql = migrate_uniforme.to_sql([("AAAA0001", '{"x": "O\'Brien"}')])
    assert sql == "UPDATE characters SET data = '{\"x\": \"O''Brien\"}' WHERE slug = 'AAAA0001';\n"
