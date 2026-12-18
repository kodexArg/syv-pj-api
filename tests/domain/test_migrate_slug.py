"""The slug-rename migration rewrites every variant once and is idempotent (run on SQLite)."""

from __future__ import annotations

import importlib.util
import json
import sqlite3
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "migrate_slug", Path(__file__).resolve().parents[2] / "worker" / "migrate_slug.py"
)
migrate_slug = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(migrate_slug)

PARES = [("viejo", "nuevo"), ("vieja", "nuevo")]
RANGOS = [("viejo", "nuevo")]


def _db() -> sqlite3.Connection:
    db = sqlite3.connect(":memory:")
    db.executescript((Path(__file__).resolve().parents[2] / "worker" / "schema.sql").read_text())
    sheet = {"identity": {"role": "Viejo"}, "tags": ["rango/viejo", "faccion/x"], "story": "una VIEJA historia"}
    db.execute("INSERT INTO characters VALUES ('AAAA0001', ?)", (json.dumps(sheet),))
    db.execute("INSERT INTO characters VALUES ('BBBB0002', ?)", (json.dumps({"tags": ["rango/otro"]}),))
    squad = {"posts": [{"name": "Viejo", "rank": "viejo", "constraints": {"rango": "viejo"}}]}
    db.execute("INSERT INTO squads VALUES ('SQAD0001', ?)", (json.dumps(squad),))
    db.execute("INSERT INTO seed_index VALUES ('s1', 'x', 'viejo', 'AAAA0001')")
    db.execute("INSERT INTO seed_index VALUES ('s2', 'x', 'otro', 'BBBB0002')")
    return db


def _counts(db) -> tuple:
    return db.execute(migrate_slug.count_sql(PARES, RANGOS)).fetchone()


def test_migration_rewrites_every_variant_and_only_matching_rows():
    db = _db()
    assert _counts(db) == (1, 1, 1)
    db.executescript(migrate_slug.build_sql(PARES, RANGOS))
    assert _counts(db) == (0, 0, 0)
    sheet = json.loads(db.execute("SELECT data FROM characters WHERE slug='AAAA0001'").fetchone()[0])
    assert sheet["tags"] == ["rango/nuevo", "faccion/x"]
    assert sheet["identity"]["role"] == "Nuevo" and sheet["story"] == "una NUEVO historia"
    squad = json.loads(db.execute("SELECT data FROM squads").fetchone()[0])
    assert squad["posts"][0] == {"name": "Nuevo", "rank": "nuevo", "constraints": {"rango": "nuevo"}}
    assert db.execute("SELECT rango FROM seed_index ORDER BY semilla").fetchall() == [("nuevo",), ("otro",)]


def test_second_run_changes_nothing():
    db = _db()
    db.executescript(migrate_slug.build_sql(PARES, RANGOS))
    before = db.total_changes
    db.executescript(migrate_slug.build_sql(PARES, RANGOS))
    assert db.total_changes == before


def test_seed_index_collision_keeps_one_row():
    db = _db()
    db.execute("INSERT INTO seed_index VALUES ('s1', 'x', 'nuevo', 'CCCC0003')")
    db.executescript(migrate_slug.build_sql(PARES, RANGOS))
    assert db.execute("SELECT count(*) FROM seed_index WHERE semilla='s1'").fetchone()[0] == 1
