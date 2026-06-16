#!/usr/bin/env python3
"""Second migration pass: the bits pass 1 missed.

- catalogos/equipo/*.md  : bias-list VALUES `rol/<sub>/<x>` -> `especialidad/...`
- reglas/habilidad_por_rol.md -> habilidad_por_especialidad.md (clave + keys)
- resources/especialidades/_moc-roles.md -> _moc-especialidades.md (retag)
- docs/*.md              : tag refs + identidad.rol + cambio_rol (prose-safe)

    uv run python scripts/migrate_rol_pass2.py /home/kodex/Dev/SyV/syv-pj
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

# Tag subcategories that unambiguously mark a `rol/<sub>` token (never "rol/rango").
TAG = re.compile(r"\brol/(oficio|combate|jerarquia|narrativo|investigacion|paranormal)\b")


def retag_tags(text: str) -> str:
    return TAG.sub(r"especialidad/\1", text)


def migrate_equipo(root: Path) -> int:
    n = 0
    for md in sorted((root / "resources" / "catalogos" / "equipo").glob("*.md")):
        t = md.read_text(encoding="utf-8")
        new = t.replace("rol/", "especialidad/")  # data file: every rol/ is a tag
        if new != t:
            md.write_text(new, encoding="utf-8")
            n += 1
    return n


def migrate_rule(root: Path) -> None:
    src = root / "resources" / "reglas" / "habilidad_por_rol.md"
    if not src.exists():
        return
    t = src.read_text(encoding="utf-8")
    t = t.replace("regla/habilidad_por_rol", "regla/habilidad_por_especialidad")
    t = t.replace("clave: habilidad_por_rol", "clave: habilidad_por_especialidad")
    t = t.replace("rol/", "especialidad/")
    t = t.replace("EXACT rol slug", "EXACT especialidad slug")
    t = t.replace("según el rol táctico", "según la especialidad táctica")
    t = t.replace("indexa por rol exacto", "indexa por especialidad exacta")
    t = t.replace("Ver [[roles]]", "Ver [[especialidades]]")
    src.write_text(t, encoding="utf-8")
    src.rename(src.with_name("habilidad_por_especialidad.md"))


def migrate_moc(root: Path) -> None:
    moc = root / "resources" / "especialidades" / "_moc-roles.md"
    if not moc.exists():
        return
    t = moc.read_text(encoding="utf-8")
    t = retag_tags(t)
    moc.write_text(t, encoding="utf-8")
    moc.rename(moc.with_name("_moc-especialidades.md"))


def migrate_docs(root: Path) -> int:
    n = 0
    targets = list((root / "docs").glob("*.md")) + [
        root / "resources" / "_moc-resources.md",
    ]
    for md in targets:
        if not md.exists():
            continue
        t = md.read_text(encoding="utf-8")
        new = retag_tags(t)
        new = new.replace("identidad.rol", "identidad.especialidad")
        new = new.replace("cambio_rol", "cambio_especialidad")
        new = new.replace("[[_moc-roles]]", "[[_moc-especialidades]]")
        if new != t:
            md.write_text(new, encoding="utf-8")
            n += 1
    return n


def main() -> None:
    root = Path(sys.argv[1]).resolve()
    eq = migrate_equipo(root)
    migrate_rule(root)
    migrate_moc(root)
    docs = migrate_docs(root)
    print(f"equipo values: {eq}\ndocs: {docs}\nrule + moc: renamed")


if __name__ == "__main__":
    main()
