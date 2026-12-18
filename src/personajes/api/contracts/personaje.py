"""`personaje` contract models — fields verbatim from MODEL.md §1 / API.md.

The response carries the persisted blocks plus the derived fields computed on
every read (`es_canon`, `fatiga_max`, `moral_max`, `fza_aportada`, `filiacion`).

"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class IdentidadModel(BaseModel):
    slug: str | None = None
    nombre: str
    sobrenombre: str | None = None
    rol: str | None = None
    especialidad: str | None = None
    genero: str
    edad: int


class AtributosModel(BaseModel):
    cuerpo: int
    mente: int
    alma: int


class AparienciaModel(BaseModel):
    rostro: str | None = None
    figura: str | None = None
    presencia: str | None = None


class MetadatosModel(BaseModel):
    creado_en: str
    canonizado_en: str | None = None
    ultima_actualizacion: str | None = None


class HitoModel(BaseModel):
    """A `hito` as stored/served in `historial[]` (MODEL.md §1.1)."""

    fecha: str
    tipo: str
    descripcion: str
    actores: list[str] = Field(default_factory=list)
    encuentro: str | None = None
    metadata: dict = Field(default_factory=dict)


class PersonajeOut(BaseModel):
    """The `personaje` response: persisted blocks + derived fields."""

    identidad: IdentidadModel
    atributos: AtributosModel
    apariencia: AparienciaModel | None = None
    tags: list[str] = Field(default_factory=list)
    historia: str | None = None
    historial: list[HitoModel] = Field(default_factory=list)
    metadatos: MetadatosModel
    retrato: str | None = None
    extras: dict | None = None

    # Derived — recomputed when serving, never persisted (MODEL.md §1).
    es_canon: bool
    fatiga_max: int
    moral_max: int
    fza_aportada: int
    filiacion: dict | None = None
    aspecto: dict | None = None


class PersonajeIn(BaseModel):
    """Body of POST /canonizar: an ephemeral payload (derived fields ignored)."""

    model_config = ConfigDict(extra="ignore")

    identidad: IdentidadModel
    atributos: AtributosModel
    apariencia: AparienciaModel | None = None
    tags: list[str] = Field(default_factory=list)
    historia: str | None = None
    historial: list[HitoModel] = Field(default_factory=list)
    metadatos: MetadatosModel | None = None
    extras: dict | None = None
