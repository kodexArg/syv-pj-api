"""Domain entities for a character (`personaje`).

Plain dataclasses, English identifiers (ADR-004). The Spanish contract surface
lives at the edge (api/contracts). The persisted shape mirrors MODEL.md §1:
identity, attributes, the flat tag list, the frozen story, the append-only
history, audit metadata and the opaque `extras` escape hatch.

Vault: #syv/pj/model #syv/pj/esquema #syv/pj/nucleo · [[MODEL]] [[hoja-personaje]]
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Identity:
    """`personaje.identidad` — who the character is. The faction vocation is the
    rango; `specialty` is the optional tactical specialty (contract:
    `identidad.especialidad`)."""

    name: str
    gender: str
    age: int
    slug: str | None = None          # opaque plate ^[A-Z0-9]{8}$; null until canonized
    nickname: str | None = None
    specialty: str | None = None     # narrative tactical specialty; null if none (NOT the especialidad/* tag)


@dataclass
class Attributes:
    """`personaje.atributos` — the only persisted numeric magnitudes (scale 2..7)."""

    cuerpo: int
    mente: int
    alma: int


@dataclass
class Milestone:
    """`hito` embedded in `personaje.historial[]` (MODEL.md §1.1). Append-only."""

    fecha: str
    tipo: str
    descripcion: str
    actores: list[str] = field(default_factory=list)
    encuentro: str | None = None
    metadata: dict = field(default_factory=dict)


@dataclass
class Metadata:
    """`personaje.metadatos` — audit timestamps. `canonizado_en` is null in ephemerals."""

    creado_en: str
    canonizado_en: str | None = None
    ultima_actualizacion: str | None = None


@dataclass
class Character:
    """The minimal entity of the universe: a character sheet (`personaje`)."""

    identity: Identity
    attributes: Attributes
    metadata: Metadata
    tags: list[str] = field(default_factory=list)
    story: str | None = None
    history: list[Milestone] = field(default_factory=list)
    extras: dict | None = None
