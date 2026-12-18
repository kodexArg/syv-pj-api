from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from ..contracts.personaje import PersonajeIn, PersonajeOut
from ..deps import get_catalog, get_repository
from ..serializers import personaje_to_contract
from ..services import canonize

router = APIRouter(tags=["canonización"])

BATCH_MAX = 100


@router.post("/canonizar", response_model=PersonajeOut | list[PersonajeOut])
async def canonizar(
    payload: PersonajeIn | list[PersonajeIn], repo=Depends(get_repository), catalog=Depends(get_catalog)
):
    """Assign a slug, freeze the story and stamp `canonizado_en` — one sheet or a list.

    Idempotent by `(semilla, faccion, rango)` when the ephemeral carries its seed.
    """
    if isinstance(payload, list):
        if len(payload) > BATCH_MAX:
            raise HTTPException(status_code=422, detail=f"hasta {BATCH_MAX} personajes por lote")
        return [personaje_to_contract(await canonize(repo, p), catalog) for p in payload]
    return personaje_to_contract(await canonize(repo, payload), catalog)
