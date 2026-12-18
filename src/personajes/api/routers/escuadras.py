"""Routes `/ejercitos`, `/escuadras` and `/escuadra/{slug}` (API.md §6)."""

from __future__ import annotations

from fastapi import APIRouter, Body, Depends, HTTPException

from ..deps import get_catalog, get_repository
from ..escuadras import SquadConflict, SquadInvalid, SquadNotFound, SquadService, squad_to_contract

router = APIRouter(tags=["escuadras"])


async def get_service(catalog=Depends(get_catalog), repo=Depends(get_repository)) -> SquadService:
    return SquadService(catalog, repo, repo)


async def _run(coro):
    try:
        return await coro
    except SquadNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except SquadConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except SquadInvalid as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.get("/ejercitos")
async def ejercitos(service=Depends(get_service)):
    return await service.armies()


@router.get("/escuadras")
async def escuadras(ejercito: str | None = None, canonizada: bool | None = None, service=Depends(get_service)):
    return [squad_to_contract(s) for s in await service.list(ejercito, canonizada)]


@router.post("/escuadras")
async def crear_escuadra(desde: str | None = None, body: dict | None = Body(default=None), service=Depends(get_service)):
    return squad_to_contract(await _run(service.create(body or {}, template=desde)))


@router.get("/escuadra/{slug}")
async def escuadra(slug: str, service=Depends(get_service)):
    return squad_to_contract(await _run(service.get(slug)))


@router.put("/escuadra/{slug}")
async def reemplazar_escuadra(slug: str, body: dict = Body(...), service=Depends(get_service)):
    return squad_to_contract(await _run(service.replace(slug, body)))


@router.delete("/escuadra/{slug}", status_code=204)
async def borrar_escuadra(slug: str, service=Depends(get_service)):
    await _run(service.delete(slug))


@router.put("/escuadra/{slug}/puesto/{orden}")
async def asignar_puesto(slug: str, orden: int, body: dict = Body(...), service=Depends(get_service)):
    if "personaje" not in body:
        raise HTTPException(status_code=422, detail="falta personaje")
    return squad_to_contract(await _run(service.assign(slug, orden, body["personaje"])))


@router.post("/escuadra/{slug}/canonizar")
async def canonizar_escuadra(slug: str, service=Depends(get_service)):
    return squad_to_contract(await _run(service.canonize(slug)))
