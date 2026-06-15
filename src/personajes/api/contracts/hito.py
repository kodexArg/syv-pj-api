"""Request body for POST /personaje/{slug}/evento — a `hito` entry.

`tipo` and `descripcion` are required; the rest defaults. `fecha` is stamped by
the server when omitted.

Vault: #syv/pj/api #syv/pj/historial · [[historial]] [[API]]
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class HitoIn(BaseModel):
    tipo: str
    descripcion: str
    fecha: str | None = None
    actores: list[str] = Field(default_factory=list)
    encuentro: str | None = None
    metadata: dict = Field(default_factory=dict)
