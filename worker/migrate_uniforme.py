#!/usr/bin/env python3
"""Dress canonical army sheets stored before the uniform SSOT (ADR-010) — deterministic, idempotent.

Reads `wrangler d1 execute --json` output of `SELECT slug, data FROM characters` and
writes the `UPDATE` statements for the sheets that need it: sheets of the two game
armies that carry no `uniforme/*` tag get their uniform drawn with seed
`extras.semilla` (else the slug) and lose `equipo/vestidura/*`. Everything else in
the sheet is kept as is. Running it twice yields no statements the second time.

Usage (from the repo root):
  uvx --from workers-py pywrangler d1 execute syv-pj --remote --json \
      --command "SELECT slug, data FROM characters" > /tmp/rows.json   # from worker/
  uv run python worker/migrate_uniforme.py /tmp/rows.json > /tmp/migrate.sql
  uvx --from workers-py pywrangler d1 execute syv-pj --remote --file /tmp/migrate.sql
"""

from __future__ import annotations

import json
import sys

from personajes.adapters.catalog.files import FileCatalog
from personajes.adapters.storage.codec import decode_character, encode
from personajes.domain.entities import Character
from personajes.domain.uniforme import is_uniform_tag
from personajes.generation.uniforme import army_of, dress


def needs_uniform(catalog, character: Character) -> bool:
    return army_of(catalog, character.tags) is not None and not any(is_uniform_tag(t) for t in character.tags)


def migrate(rows: list[dict], catalog=None) -> list[tuple[str, str]]:
    """`[(slug, new_data)]` for the rows that change."""
    catalog = catalog or FileCatalog()
    out = []
    for row in rows:
        character = decode_character(row["data"])
        if not needs_uniform(catalog, character):
            continue
        seed = str((character.extras or {}).get("semilla") or character.identity.slug)
        dress(catalog, character, seed)
        out.append((row["slug"], encode(character)))
    return out


def _sql_text(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def to_sql(changes: list[tuple[str, str]]) -> str:
    return "".join(
        f"UPDATE characters SET data = {_sql_text(data)} WHERE slug = {_sql_text(slug)};\n" for slug, data in changes
    )


def _rows(payload) -> list[dict]:
    # wrangler --json: a list of result sets, each with `results`.
    if isinstance(payload, list) and payload and "results" in payload[0]:
        return [r for block in payload for r in block["results"]]
    return payload


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as fh:
        sys.stdout.write(to_sql(migrate(_rows(json.load(fh)))))
