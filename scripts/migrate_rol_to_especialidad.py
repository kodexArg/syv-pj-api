#!/usr/bin/env python3
"""One-shot migration: rename the `rol` axis to `especialidad` in the syv-pj
resources (structured data only — docs/rules are hand-edited).

Scope (run against a syv-pj repo root):
- resources/roles/            -> resources/especialidades/   (dir + pool files)
- pool file slugs/tags        rol/<sub>/<x>  -> especialidad/<sub>/<x>
- pool filenames              rol-<sub>-<x>.md -> especialidad-<sub>-<x>.md
- the null sentinel           sin_rol -> sin_especialidad
- mock personajes             `rol:` field + rol/* tags + [[rol-...]] wikilinks
- equipo catalogos            sesgo_rol -> sesgo_especialidad

Idempotent-ish: safe to inspect the diff before committing.

    uv run python scripts/migrate_rol_to_especialidad.py /home/kodex/Dev/SyV/syv-pj
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

SUBS = "combate|investigacion|oficio|paranormal"


def _retag(text: str) -> str:
    """Token-level rename used by both pools and mocks (never touches rol_cultural)."""
    # null sentinel first (explicit), then the slashed tag/slug namespace.
    text = text.replace("rol/sin-rol", "especialidad/sin-especialidad")
    text = re.sub(r"\bsin_rol\b", "sin_especialidad", text)
    text = text.replace("rol/", "especialidad/")          # rol/combate/fusilero, rol/combate
    text = re.sub(rf"\brol-({SUBS})", r"especialidad-\1", text)  # filename refs / wikilinks
    return text


def migrate_pools(root: Path) -> int:
    src = root / "resources" / "roles"
    dst = root / "resources" / "especialidades"
    if src.exists():
        src.rename(dst)
    touched = 0
    for md in sorted(dst.rglob("*.md")):
        text = md.read_text(encoding="utf-8")
        new = _retag(text)
        if new != text:
            md.write_text(new, encoding="utf-8")
            touched += 1
        # rename the pool file itself (rol-combate-x.md -> especialidad-combate-x.md)
        name = md.name
        if name.startswith("rol-"):
            md.rename(md.with_name("especialidad-" + name[len("rol-"):]))
    return touched


def migrate_mocks(root: Path) -> int:
    pers = root / "resources" / "personajes"
    touched = 0
    for md in sorted(pers.glob("*.md")):
        text = md.read_text(encoding="utf-8")
        new = text
        # `rol: sin_rol` -> no specialty
        new = re.sub(r"(?m)^rol:\s*sin_rol\s*$", "especialidad: null", new)
        # `rol: rol-combate-x` (and any rol: value) -> especialidad: ...
        new = re.sub(r"(?m)^rol:\s", "especialidad: ", new)
        new = _retag(new)
        if new != text:
            md.write_text(new, encoding="utf-8")
            touched += 1
    return touched


def migrate_equipo(root: Path) -> int:
    eq = root / "resources" / "catalogos" / "equipo"
    touched = 0
    for md in sorted(eq.glob("*.md")):
        text = md.read_text(encoding="utf-8")
        new = text.replace("sesgo_rol", "sesgo_especialidad")
        if new != text:
            md.write_text(new, encoding="utf-8")
            touched += 1
    return touched


def main() -> None:
    root = Path(sys.argv[1]).resolve()
    assert (root / "resources").is_dir(), f"no resources/ under {root}"
    pools = migrate_pools(root)
    mocks = migrate_mocks(root)
    equipo = migrate_equipo(root)
    print(f"pools touched: {pools}\nmocks touched: {mocks}\nequipo touched: {equipo}")


if __name__ == "__main__":
    main()
