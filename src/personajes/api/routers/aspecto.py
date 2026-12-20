"""Route `/aspecto` (API.md §1) — draw a Cadena de Mando uniform with pinned pieces."""

from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, HTTPException, Query

from ...domain import uniforme
from ...generation.rng import PortableRng
from ..deps import get_catalog
from ..escuadras import army

router = APIRouter(tags=["cadena de mando"])

ATTEMPTS = 64
SEXOS = ("Chica", "Chico")


@router.get("/aspecto")
async def aspecto(
    ejercito: str,
    puesto: str = "Soldado",
    sexo: str | None = None,
    semilla: int | None = None,
    fijo: list[str] = Query(default=[]),
    catalog=Depends(get_catalog),
):
    """Draw the whole uniform; pinned pieces stay and the rest is drawn compatible with them."""
    found = army(catalog, ejercito)
    reglas = catalog.uniforme()
    rules = reglas["pasos"]
    if found is None:
        raise HTTPException(status_code=404, detail=f"ejército desconocido: {ejercito}")
    if puesto not in {"Soldado", *rules["puesto_por_numero"].values()}:
        raise HTTPException(status_code=404, detail=f"puesto desconocido: {puesto}")
    if sexo is not None and sexo not in SEXOS:
        raise HTTPException(status_code=422, detail="sexo es Chica o Chico")
    pairs = []
    for item in fijo:
        name, sep, value = item.partition(":")
        if not sep:
            raise HTTPException(status_code=422, detail=f"fijo es <paso>:<valor>: {item}")
        pairs.append((name.strip(), value.strip()))
    try:
        fixed = uniforme.parse_fixed(rules, pairs)
    except KeyError as exc:
        raise HTTPException(status_code=422, detail=exc.args[0])

    if semilla is None:
        semilla = secrets.randbits(31)
    profile = reglas["ejercitos"][found["nombre"]]
    reason = "sin combinación"
    for attempt in range(ATTEMPTS):
        rng = PortableRng(f"{semilla}:aspecto:{attempt}")
        chosen_sexo = sexo or SEXOS[int(rng.random() * 2)]
        try:
            decision = uniforme.decide(rules, profile, puesto, chosen_sexo, rng, fixed)
            if not {"barba", "bigote"} & set(fixed):
                uniforme.apply_vello(decision, profile, chosen_sexo, PortableRng(f"{semilla}:aspecto:{attempt}:vello"))
        except uniforme.Incompatible as exc:
            reason = str(exc)
            continue
        return {
            "semilla": semilla,
            "ejercito": ejercito,
            "puesto": puesto,
            "sexo": chosen_sexo,
            "aspecto": decision,
            "tags": uniforme.to_tags(rules, decision),
        }
    raise HTTPException(status_code=409, detail=f"lo fijado es incompatible: {reason}")
