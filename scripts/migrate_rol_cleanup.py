#!/usr/bin/env python3
"""Final `rol` cleanup in syv-pj: remove `rol_cultural` and rename the remaining
character-model references to `especialidad` / `rango`.

Preserves the legitimately-generic uses (`juego de rol` = the RPG use-case),
which would lose meaning if forced to `especialidad`.

    uv run python scripts/migrate_rol_cleanup.py /home/kodex/Dev/SyV/syv-pj
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

# Character-model phrases → especialidad / rango. Order matters (longest first).
PHRASES = [
    ("rol operativo", "especialidad"),
    ("Rol operativo", "Especialidad"),
    ("rol/rango", "rango"),            # "atributos por rol/rango" → "por rango" (attrs are rango-driven)
    ("rango/rol", "rango/especialidad"),
    ("habilidad_por_rol", "habilidad_por_especialidad"),
]


def strip_rol_cultural(root: Path) -> int:
    n = 0
    for md in sorted((root / "resources" / "rangos").glob("*.md")):
        lines = md.read_text(encoding="utf-8").splitlines(keepends=True)
        kept = [ln for ln in lines if not re.match(r"\s*rol_cultural:", ln)]
        if len(kept) != len(lines):
            md.write_text("".join(kept), encoding="utf-8")
            n += 1
    return n


def rename_phrases(root: Path, rel_globs: list[str]) -> int:
    n = 0
    for pattern in rel_globs:
        for md in sorted(root.glob(pattern)):
            t = md.read_text(encoding="utf-8")
            new = t
            for a, b in PHRASES:
                new = new.replace(a, b)
            if new != t:
                md.write_text(new, encoding="utf-8")
                n += 1
    return n


def main() -> None:
    root = Path(sys.argv[1]).resolve()
    stripped = strip_rol_cultural(root)
    renamed = rename_phrases(root, ["docs/*.md", "*.md", "resources/reglas/*.md"])
    print(f"rangos stripped of rol_cultural: {stripped}\nfiles phrase-renamed: {renamed}")


if __name__ == "__main__":
    main()
