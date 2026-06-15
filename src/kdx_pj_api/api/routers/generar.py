"""Route `/generar` (API.md §2) — the full procedural flow.

Semantically equivalent to GET /personaje; returns the same ephemeral payload.

Vault: #syv/pj/api #syv/pj/generacion · [[API]] [[generacion-procedural]]
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse

from ..contracts.personaje import PersonajeOut
from ..deps import get_catalog, get_prose
from ..serializers import personaje_to_contract, prune_fields
from ..services import InviableTags, generate_ephemeral

router = APIRouter(tags=["generación"])


@router.get("/generar", response_model=PersonajeOut)
async def generar(
    faccion: str | None = None,
    rango: str | None = None,
    semilla: str | None = None,
    campos: str | None = None,
    tag: list[str] = Query(default=[]),
    catalog=Depends(get_catalog),
    prose=Depends(get_prose),
):
    """Run the 8-phase pipeline and return an ephemeral ready to canonize."""
    try:
        character = await generate_ephemeral(
            catalog=catalog, prose=prose, faccion=faccion, rango=rango,
            semilla=semilla, required_tags=tag,
        )
    except InviableTags as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    payload = personaje_to_contract(character)
    if campos:
        return JSONResponse(prune_fields(payload, campos.split(",")))
    return payload
