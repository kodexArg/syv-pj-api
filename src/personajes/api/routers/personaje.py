"""Routes under `/personaje` (API.md §1).

"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse

from ...generation.comfy_workflow import build_workflow
from ..contracts.hito import HitoIn
from ..contracts.personaje import HitoModel, PersonajeOut
from ..deps import get_catalog, get_prose, get_repository
from ..serializers import personaje_to_contract, prune_fields
from ..services import EjemploInmutable, InviableTags, apply_event, generate_ephemeral

router = APIRouter(tags=["personajes"])


def _maybe_prune(payload: dict, campos: str | None):
    if campos:
        return JSONResponse(prune_fields(payload, campos.split(",")))
    return payload


@router.get("/personaje", response_model=PersonajeOut)
async def generar_personaje(
    faccion: str | None = None,
    rango: str | None = None,
    semilla: str | None = None,
    campos: str | None = None,
    tag: list[str] = Query(default=[]),
    catalog=Depends(get_catalog),
    prose=Depends(get_prose),
):
    """Generate an ephemeral character. 409 if the required tag combo is inviable."""
    try:
        character = await generate_ephemeral(
            catalog=catalog, prose=prose, faccion=faccion, rango=rango,
            semilla=semilla, required_tags=tag,
        )
    except InviableTags as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return _maybe_prune(personaje_to_contract(character), campos)


@router.get("/personaje/{slug}", response_model=PersonajeOut)
async def ficha_personaje(slug: str, campos: str | None = None, repo=Depends(get_repository)):
    """Current sheet of the canonical character with this slug. 404 if unknown."""
    character = await repo.get(slug)
    if character is None:
        raise HTTPException(status_code=404, detail="personaje no encontrado")
    return _maybe_prune(personaje_to_contract(character), campos)


@router.get("/personaje/{slug}/historial", response_model=list[HitoModel])
async def historial_personaje(slug: str, repo=Depends(get_repository)):
    """Only the `historial[]` of the character. 404 if unknown."""
    character = await repo.get(slug)
    if character is None:
        raise HTTPException(status_code=404, detail="personaje no encontrado")
    return personaje_to_contract(character)["historial"]


@router.get("/personaje/{slug}/workflow")
async def workflow_personaje(slug: str, repo=Depends(get_repository)):
    """ComfyUI API-JSON workflow (deterministic portrait). 404 if unknown.

    Proposed contract text for `syv-pj/API.md` (ADR-003, not written from here):
    see mesa/api-plan.md `## Contrato HTTP propuesto`.
    """
    character = await repo.get(slug)
    if character is None:
        raise HTTPException(status_code=404, detail="personaje no encontrado")
    return JSONResponse(build_workflow(character))


@router.post("/personaje/{slug}/evento", response_model=PersonajeOut)
async def registrar_evento(slug: str, hito: HitoIn, repo=Depends(get_repository)):
    """Register a hito on a canonical character and return the updated sheet."""
    try:
        character = await apply_event(repo, slug, hito)
    except EjemploInmutable as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    if character is None:
        raise HTTPException(status_code=404, detail="personaje no encontrado")
    return personaje_to_contract(character)
