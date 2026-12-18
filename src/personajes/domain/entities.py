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
    portrait: str | None = None


@dataclass
class Post:
    """One squad post (MODEL.md §4): who may fill it and who does."""

    order: int
    name: str
    rank: str | None = None
    specialty: str | None = None
    constraints: dict = field(default_factory=dict)
    character: str | None = None


@dataclass
class Squad:
    """A squad of 1..16 posts of one army; frozen once canonized (MODEL.md §4)."""

    slug: str
    name: str
    army: str
    metadata: Metadata
    constraints: dict = field(default_factory=dict)
    posts: list[Post] = field(default_factory=list)
