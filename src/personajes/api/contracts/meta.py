"""Contract models for the /meta/* catalog routes (API.md §4-5).

Vault: #syv/pj/api · [[API]] [[sistema-tags]]
"""

from __future__ import annotations

from pydantic import BaseModel


class FaccionOut(BaseModel):
    """GET /meta/facciones (API.md §4.1)."""

    slug: str
    nombre: str
    descripcion: str


class AtributosBaseModel(BaseModel):
    cuerpo: int
    mente: int
    alma: int


class RangoOut(BaseModel):
    """GET /meta/rangos (API.md §4.2). `rol_cultural` resolved for one faction."""

    slug: str
    nombre: str
    faccion: str
    atributos_base: AtributosBaseModel
    mando_default: str | None = None
    rol_cultural: str


class EncuentroOut(BaseModel):
    """GET /meta/encuentro/nuevo (API.md §5.1)."""

    patente: str
