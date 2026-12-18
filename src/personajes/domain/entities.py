from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Identity:
    name: str
    gender: str
    age: int
    slug: str | None = None
    nickname: str | None = None
    specialty: str | None = None
    role: str | None = None


@dataclass
class Appearance:
    face: str | None = None
    figure: str | None = None
    presence: str | None = None


@dataclass
class Attributes:
    cuerpo: int
    mente: int
    alma: int


@dataclass
class Milestone:
    fecha: str
    tipo: str
    descripcion: str
    actores: list[str] = field(default_factory=list)
    encuentro: str | None = None
    metadata: dict = field(default_factory=dict)


@dataclass
class Metadata:
    creado_en: str
    canonizado_en: str | None = None
    ultima_actualizacion: str | None = None


@dataclass
class Character:
    identity: Identity
    attributes: Attributes
    metadata: Metadata
    tags: list[str] = field(default_factory=list)
    story: str | None = None
    history: list[Milestone] = field(default_factory=list)
    extras: dict | None = None
    appearance: Appearance | None = None
