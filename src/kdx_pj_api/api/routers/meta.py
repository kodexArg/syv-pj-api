"""Routes under `/meta` (API.md §4-5) — catalogs and generators.

Specific routes are declared BEFORE the generic `/meta/{categoria}` so they win
the match (FastAPI resolves in declaration order).

Vault: #syv/pj/api · [[API]] [[sistema-tags]]
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from ..contracts.meta import EncuentroOut, FaccionOut, RangoOut
from ..deps import get_catalog, get_encounter_plates

router = APIRouter(prefix="/meta", tags=["meta"])

# Suggested, open list (MODEL.md §1.1 / historial.md).
_TIPOS_HITO = [
    "combate", "ascenso", "cambio_rol", "cambio_rango", "cambio_mando",
    "triple_cero", "mejora_atributo", "agregar_tag", "quitar_tag",
    "formacion_lealtad", "identificacion_nemesis", "ruptura_lealtad",
    "herida", "recuperacion", "condecoracion", "traslado",
    "licencia", "desercion", "muerte",
]


@router.get("/facciones", response_model=list[FaccionOut])
async def meta_facciones(catalog=Depends(get_catalog)):
    """Canonical factions with a short lore descriptor (API.md §4.1)."""
    return catalog.facciones()


@router.get("/rangos", response_model=list[RangoOut])
async def meta_rangos(catalog=Depends(get_catalog)):
    """Ranks with their deterministic attribute table and per-faction role (API.md §4.2)."""
    faccion_slugs = [f["slug"] for f in catalog.facciones()]
    salida: list[dict] = []
    for rango in catalog.rangos():
        cultural = rango.get("rol_cultural", {})
        for faccion in faccion_slugs:
            if faccion not in cultural:
                continue
            salida.append(
                {
                    "slug": rango["slug"],
                    "nombre": rango["nombre"],
                    "faccion": faccion,
                    "atributos_base": rango["atributos_base"],
                    "mando_default": rango.get("mando_default"),
                    "rol_cultural": cultural[faccion],
                }
            )
    return salida


@router.get("/tipos_hito", response_model=list[str])
async def meta_tipos_hito():
    """Suggested, open enumeration of milestone types (API.md §4.3)."""
    return _TIPOS_HITO


@router.get("/encuentro/nuevo", response_model=EncuentroOut)
async def meta_encuentro_nuevo(plates=Depends(get_encounter_plates)):
    """Generate a unique opaque encounter plate (API.md §5.1)."""
    return {"patente": plates.nuevo()}


@router.get("/{categoria}/{subcategoria}", response_model=list[dict])
async def meta_subcategoria(categoria: str, subcategoria: str, catalog=Depends(get_catalog)):
    """Catalog entries of a category filtered by subcategory (e.g. `/meta/equipo/arma`)."""
    return [e for e in catalog.categoria(categoria) if e.get("subcategoria") == subcategoria]


@router.get("/{categoria}", response_model=list[dict])
async def meta_categoria(categoria: str, catalog=Depends(get_catalog)):
    """Curated catalog entries for a tag category (API.md §4.4)."""
    if categoria in {"facciones", "rangos", "tipos_hito"}:
        raise HTTPException(status_code=404, detail="categoría reservada")
    return catalog.categoria(categoria)
