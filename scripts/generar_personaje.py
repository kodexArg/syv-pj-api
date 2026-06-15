#!/usr/bin/env python3
"""Thin HTTP client to exercise `GET /generar` against a running syv-personajes.

A throwaway probe, not part of the package: it talks to the API exactly like any
external frontend would (one request, contract-shaped JSON back), so it doubles
as a smoke test for the deployed surface.

Run the server first:

    uv run uvicorn personajes.api.app:app --port 8000

Then:

    uv run scripts/generar_personaje.py
    uv run scripts/generar_personaje.py --faccion fuerzas_armadas --semilla demo-1
    uv run scripts/generar_personaje.py --tag aspecto.tirador --tag rol.combate.fusilero
"""

from __future__ import annotations

import argparse
import sys

import httpx


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Genera un personaje aleatorio vía la API.")
    p.add_argument("--base-url", default="http://127.0.0.1:8000")
    p.add_argument("--faccion", default=None, help="Sesga la facción (slug).")
    p.add_argument("--rango", default=None, help="Fija el rango (slug).")
    p.add_argument("--semilla", default=None, help="Semilla → resultado reproducible.")
    p.add_argument("--tag", action="append", default=[], help="Tag requerido (repetible).")
    p.add_argument("--raw", action="store_true", help="Imprime el JSON crudo y termina.")
    return p.parse_args()


def build_params(args: argparse.Namespace) -> dict[str, object]:
    params: dict[str, object] = {}
    if args.faccion:
        params["faccion"] = args.faccion
    if args.rango:
        params["rango"] = args.rango
    if args.semilla:
        params["semilla"] = args.semilla
    if args.tag:
        params["tag"] = args.tag  # httpx repite la clave por cada elemento
    return params


def render(pj: dict) -> str:
    ident = pj.get("identidad", {})
    fil = pj.get("filiacion", {})
    nombre = ident.get("nombre") or ident.get("nombre_completo") or "¿?"
    sobrenombre = ident.get("sobrenombre")
    apodo = f' "{sobrenombre}"' if sobrenombre else ""
    tags = pj.get("tags", [])
    lines = [
        f"  {nombre}{apodo}",
        f"  facción/rango : {fil.get('faccion', '—')} · {fil.get('rango', '—')}",
        f"  rol           : {ident.get('rol', '—')}",
        f"  género/edad   : {ident.get('genero', '—')} · {ident.get('edad', '—')}",
        f"  atributos     : {pj.get('atributos', {})}",
        f"  tags ({len(tags):>2})     : {', '.join(map(str, tags))}",
    ]
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    url = f"{args.base_url}/generar"
    try:
        resp = httpx.get(url, params=build_params(args), timeout=10.0)
    except httpx.ConnectError:
        print(f"✗ No hay server en {args.base_url} — levantá uvicorn primero.", file=sys.stderr)
        return 2

    if resp.status_code != 200:
        print(f"✗ {resp.status_code} {resp.reason_phrase}\n{resp.text}", file=sys.stderr)
        return 1

    pj = resp.json()
    if args.raw:
        print(resp.text)
        return 0

    print(f"✓ {resp.status_code} GET {resp.request.url}\n")
    print(render(pj))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
