"""Seeds the catalog (factions, subfactions) into SQLite at startup — ADR-007.

Strategy chosen for the catalog: the YAML files are the **seed** (mock data); the
generation path reads an in-memory sync snapshot of them (the `CatalogProvider`),
while this module **mirrors** that data into the durable DB on each boot. So the
catalog is both fast to draw from (RAM snapshot) and persisted (DB) — the SQLite
store is the durable backup, not the generation hot-path.

Idempotent: `INSERT OR REPLACE` keyed by slug, run every startup. The domain never
imports aiosqlite; this is an edge adapter (ADR-006). D1 *is* SQLite, so the same
schema transfers ≈ 1:1 to the deferred Cloudflare adapter (ADR-005).

"""

from __future__ import annotations

from pathlib import Path

import aiosqlite

from ...domain.catalog import parents_of

from ...ports.catalog import CatalogProvider

_CREATE_FACCIONES = """
CREATE TABLE IF NOT EXISTS facciones (
    slug         TEXT PRIMARY KEY,
    nombre       TEXT NOT NULL,
    descripcion  TEXT,
    probabilidad INTEGER,
    doc          TEXT
)
"""

_CREATE_SUBFACCIONES = """
CREATE TABLE IF NOT EXISTS subfacciones (
    slug          TEXT PRIMARY KEY,
    nombre        TEXT NOT NULL,
    faccion_padre TEXT NOT NULL,
    descripcion   TEXT,
    probabilidad  INTEGER,
    doc           TEXT
)
"""


async def seed_catalog(db_path: str, catalog: CatalogProvider) -> None:
    """Mirror the YAML catalog snapshot into SQLite (idempotent, runs at startup)."""
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(db_path) as db:
        await db.execute(_CREATE_FACCIONES)
        await db.execute(_CREATE_SUBFACCIONES)
        await db.executemany(
            "INSERT OR REPLACE INTO facciones VALUES (?, ?, ?, ?, ?)",
            [
                (f["slug"], f["nombre"], f.get("descripcion"), f.get("probabilidad"), f.get("doc"))
                for f in catalog.facciones()
            ],
        )
        await db.executemany(
            "INSERT OR REPLACE INTO subfacciones VALUES (?, ?, ?, ?, ?, ?)",
            [
                (s["slug"], s["nombre"], ",".join(parents_of(s)), s.get("descripcion"),
                 s.get("probabilidad"), s.get("doc"))
                for s in catalog.subfacciones()
            ],
        )
        await db.commit()
