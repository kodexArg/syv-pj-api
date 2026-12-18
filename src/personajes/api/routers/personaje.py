"""Routes under `/personaje` (API.md §1).

"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse, Response

from ...generation.comfy_workflow import build_workflow
from ..contracts.hito import HitoIn
from ..contracts.personaje import HitoModel, PersonajeOut
from ..deps import get_catalog, get_portraits, get_prose, get_repository
from ..escuadras import SquadService, army
from ..serializers import personaje_to_contract, prune_fields
from ..services import LIST_MAX, EjemploInmutable, InviableTags, apply_event, generate_ephemeral, list_canonical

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


@router.get("/personajes")
async def listar_personajes(
    faccion: str | None = None,
    ejercito: str | None = None,
    rango: str | None = None,
    genero: str | None = None,
    edad_min: int | None = None,
    edad_max: int | None = None,
    cuerpo_min: int | None = None,
    cuerpo_max: int | None = None,
    mente_min: int | None = None,
    mente_max: int | None = None,
    alma_min: int | None = None,
    alma_max: int | None = None,
    tag: list[str] = Query(default=[]),
    foto: bool | None = None,
    asignado: bool | None = None,
    pagina: int = Query(default=1, ge=1),
    por_pagina: int = Query(default=50, ge=1, le=LIST_MAX),
    catalog=Depends(get_catalog),
    repo=Depends(get_repository),
):
    """Canonical characters, filtered and paged (API.md §1 `GET /personajes`)."""
    criteria = {
        "faccion": faccion, "rango": rango, "genero": genero,
        "edad_min": edad_min, "edad_max": edad_max,
        "cuerpo_min": cuerpo_min, "cuerpo_max": cuerpo_max,
        "mente_min": mente_min, "mente_max": mente_max,
        "alma_min": alma_min, "alma_max": alma_max,
        "foto": foto, "tags": tag,
    }
    if ejercito:
        found = army(catalog, ejercito)
        criteria["tags"] = [*tag, f"faccion/{found['faccion'] if found else ejercito}"]
    criteria = {k: v for k, v in criteria.items() if v not in (None, [])}
    assigned = set(await SquadService(catalog, repo, repo).assigned()) if asignado is not None else set()
    page = await list_canonical(
        repo, criteria, asignado=asignado, assigned_slugs=assigned, pagina=pagina, por_pagina=por_pagina
    )
    page["personajes"] = [personaje_to_contract(c) for c in page["personajes"]]
    return page


_PORTRAIT_TYPES = {"image/png", "image/jpeg", "image/webp"}
_PORTRAIT_MAX = 5 * 1024 * 1024


@router.put("/personaje/{slug}/retrato", response_model=PersonajeOut)
async def subir_retrato(slug: str, request: Request, repo=Depends(get_repository), portraits=Depends(get_portraits)):
    """Store the character's photo and point `retrato` at it."""
    character = await repo.get(slug)
    if character is None:
        raise HTTPException(status_code=404, detail="personaje no encontrado")
    content_type = (request.headers.get("content-type") or "").split(";")[0].strip().lower()
    if content_type not in _PORTRAIT_TYPES:
        raise HTTPException(status_code=415, detail="el retrato debe ser image/png, image/jpeg o image/webp")
    data = await request.body()
    if len(data) > _PORTRAIT_MAX:
        raise HTTPException(status_code=413, detail="el retrato pasa de 5 MB")
    if not data:
        raise HTTPException(status_code=422, detail="retrato vacío")
    await portraits.put(slug, data, content_type)
    character.portrait = f"/personaje/{slug}/retrato"
    await repo.save(character)
    return personaje_to_contract(character)


@router.get("/personaje/{slug}/retrato")
async def ver_retrato(slug: str, repo=Depends(get_repository), portraits=Depends(get_portraits)):
    """The character's photo, with its content type."""
    character = await repo.get(slug)
    stored = await portraits.get(slug) if character is not None and character.portrait else None
    if stored is None:
        raise HTTPException(status_code=404, detail="retrato no encontrado")
    data, content_type = stored
    return Response(content=data, media_type=content_type)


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
