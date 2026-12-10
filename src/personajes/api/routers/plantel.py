"""Route `/plantel` (API.md §2.1) — the Cadena de Mando roster in Godot's schema."""

from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, HTTPException

from ..deps import get_catalog, get_prose
from ..plantel import EjercitoDesconocido, build_plantel

router = APIRouter(tags=["cadena de mando"])


@router.get("/plantel", response_model=list[dict])
async def plantel(
    ejercito: str | None = None,
    semilla: int | None = None,
    catalog=Depends(get_catalog),
    prose=Depends(get_prose),
):
    """Generate the 16 posts of one army, or the 32 of both, in one call."""
    if semilla is None:
        semilla = secrets.randbits(31)
    try:
        return await build_plantel(catalog=catalog, prose=prose, semilla=semilla, ejercito=ejercito)
    except EjercitoDesconocido as exc:
        raise HTTPException(status_code=404, detail=f"ejército desconocido: {exc}")
