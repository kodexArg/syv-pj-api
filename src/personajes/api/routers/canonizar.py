"""Route `/canonizar` (API.md §1/§3) — persist an ephemeral as canonical.

Vault: #syv/pj/api · [[API]]
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from ..contracts.personaje import PersonajeIn, PersonajeOut
from ..deps import get_repository
from ..serializers import personaje_to_contract
from ..services import canonize

router = APIRouter(tags=["canonización"])


@router.post("/canonizar", response_model=PersonajeOut)
async def canonizar(payload: PersonajeIn, repo=Depends(get_repository)):
    """Assign a slug, freeze the story and stamp `canonizado_en`.

    Idempotent by `(semilla, faccion, rango)` when the ephemeral carries its seed.
    """
    character = await canonize(repo, payload)
    return personaje_to_contract(character)
