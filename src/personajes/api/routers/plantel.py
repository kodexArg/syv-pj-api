"""Route `/plantel` (API.md §2.1) — the Cadena de Mando roster, generated or canonized."""

from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, HTTPException

from ..deps import get_catalog, get_prose, get_repository
from ..plantel import FORMATOS, EjercitoDesconocido, build_plantel, build_plantel_canonizado

router = APIRouter(tags=["cadena de mando"])


@router.get("/plantel", response_model=dict)
async def plantel(
    ejercito: str | None = None,
    semilla: int | None = None,
    canonizado: bool = False,
    formato: str = "barraca",
    catalog=Depends(get_catalog),
    prose=Depends(get_prose),
    repo=Depends(get_repository),
):
    """Generate the 16 posts of one army, or the 32 of both; or read the canonized roster."""
    if formato not in FORMATOS:
        raise HTTPException(status_code=422, detail=f"formato desconocido: {formato}")
    try:
        if canonizado:
            return await build_plantel_canonizado(
                catalog=catalog, repo=repo, squads=repo, ejercito=ejercito, formato=formato
            )
        if semilla is None:
            semilla = secrets.randbits(31)
        return await build_plantel(catalog=catalog, prose=prose, semilla=semilla, ejercito=ejercito, formato=formato)
    except EjercitoDesconocido as exc:
        raise HTTPException(status_code=404, detail=f"ejército desconocido: {exc}")
