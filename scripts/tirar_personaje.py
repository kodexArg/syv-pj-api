#!/usr/bin/env python3
"""Tira un personaje y lo imprime formateado en YAML — sin servidor.

Corre el pipeline de generación in-process (mismos adapters que la API: catálogo
desde el submódulo, prosa stub) y vuelca el payload del contrato como YAML.

    uv run python scripts/tirar_personaje.py
    uv run python scripts/tirar_personaje.py --faccion fuerzas_armadas --semilla demo-1
    uv run python scripts/tirar_personaje.py --rango grumete --tag aspecto/tirador
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import yaml  # noqa: E402

from personajes.adapters.catalog.files import FileCatalog  # noqa: E402
from personajes.adapters.prose.stub import StubProseProvider  # noqa: E402
from personajes.api.serializers import personaje_to_contract  # noqa: E402
from personajes.api.services import InviableTags, generate_ephemeral  # noqa: E402


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Tira un personaje y lo imprime en YAML.")
    p.add_argument("--faccion", default=None, help="Sesga la facción (slug).")
    p.add_argument("--rango", default=None, help="Fija el rango (slug).")
    p.add_argument("--semilla", default=None, help="Semilla → resultado reproducible.")
    p.add_argument("--tag", action="append", default=[], help="Tag requerido (repetible).")
    return p.parse_args()


async def tirar(args: argparse.Namespace) -> dict:
    character = await generate_ephemeral(
        catalog=FileCatalog(),
        prose=StubProseProvider(),
        faccion=args.faccion,
        rango=args.rango,
        semilla=args.semilla,
        required_tags=args.tag,
    )
    return personaje_to_contract(character)


def main() -> int:
    args = parse_args()
    try:
        payload = asyncio.run(tirar(args))
    except InviableTags as exc:
        print(f"✗ combinación inviable: {exc}", file=sys.stderr)
        return 1
    print(
        yaml.safe_dump(payload, allow_unicode=True, sort_keys=False, default_flow_style=False),
        end="",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
