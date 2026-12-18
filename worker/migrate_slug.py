#!/usr/bin/env python3
"""Rename a word everywhere in the stored data — deterministic, idempotent SQL for D1.

Generic on purpose: the old word is an argument, never written in the repo. Rewrites
every case variant (`old`, `Old`, `OLD`) of each `--par old:new` inside the JSON blobs
of `characters` and `squads` (tags, derived names a sheet stored, squad post names,
ranks and filters, prose), and the `rango` column of `seed_index` for `--rango
old:new` (the `POST /canonizar` idempotency key). Only rows that still contain an old
word are touched, so a second run changes nothing.

Usage:
  uv run python worker/migrate_slug.py --rango <viejo>:patriota \
      --par <viejo>:patriota --par <vieja>:patriota > /tmp/migracion.sql
"""

from __future__ import annotations

import argparse
import sys

TABLES = ("characters", "squads")


def _q(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


def variants(old: str, new: str) -> list[tuple[str, str]]:
    pairs = [(old, new), (old.capitalize(), new.capitalize()), (old.upper(), new.upper())]
    return list(dict.fromkeys(pairs))


def build_sql(pares: list[tuple[str, str]], rangos: list[tuple[str, str]]) -> str:
    replaced = "data"
    for old, new in pares:
        for a, b in variants(old, new):
            replaced = f"REPLACE({replaced}, {_q(a)}, {_q(b)})"
    # SQLite LIKE is case-insensitive for ASCII: one pattern per word covers its variants.
    touched = " OR ".join(f"data LIKE {_q('%' + old + '%')}" for old, _ in pares)
    lines = [f"UPDATE {table} SET data = {replaced} WHERE {touched};" for table in TABLES]
    for old, new in rangos:
        lines.append(f"UPDATE OR REPLACE seed_index SET rango = {_q(new)} WHERE rango = {_q(old)};")
    return "\n".join(lines) + "\n"


def count_sql(pares: list[tuple[str, str]], rangos: list[tuple[str, str]]) -> str:
    """One row of counts: rows that still carry an old word, per table."""
    like = lambda col: " OR ".join(f"{col} LIKE {_q('%' + old + '%')}" for old, _ in pares)  # noqa: E731
    seeds = " OR ".join(f"rango = {_q(old)}" for old, _ in rangos) or "0"
    return (
        f"SELECT (SELECT count(*) FROM characters WHERE {like('data')}) AS characters,"
        f" (SELECT count(*) FROM squads WHERE {like('data')}) AS squads,"
        f" (SELECT count(*) FROM seed_index WHERE {seeds}) AS seed_index;\n"
    )


def _pair(text: str) -> tuple[str, str]:
    old, sep, new = text.partition(":")
    if not (sep and old and new):
        raise argparse.ArgumentTypeError(f"se espera viejo:nuevo, no {text!r}")
    return old, new


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--par", type=_pair, action="append", default=[], required=True)
    parser.add_argument("--rango", type=_pair, action="append", default=[])
    parser.add_argument("--contar", action="store_true", help="solo la consulta de conteo")
    args = parser.parse_args()
    sys.stdout.write((count_sql if args.contar else build_sql)(args.par, args.rango))
