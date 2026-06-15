"""The prose port — the single async I/O boundary of the pipeline (ADR-006).

Phase 8 awaits a `ProseProvider` to write `personaje.historia`. Today the stub
adapter returns lorem ipsum; tomorrow a Workers AI adapter plugs in here without
touching the domain. Everything else in the pipeline is pure and synchronous.

Vault: #syv/pj/generacion · [[generacion-procedural]]
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable


@dataclass
class ProseContext:
    """Everything phases 1-7 fixed, handed to the model to anchor the story.

    `metadatos` carries optional caller-supplied anchors (fixed origin, an imposed
    trait) — extra text woven into the prompt. The provider decides how to use it.
    """

    nombre: str
    genero: str
    edad: int
    faccion: str | None
    rango: str | None
    tags: list[str] = field(default_factory=list)
    metadatos: dict = field(default_factory=dict)


@runtime_checkable
class ProseProvider(Protocol):
    """Writes the biographical prose (120-200 words) from the fixed phases."""

    async def write(self, context: ProseContext) -> str: ...
