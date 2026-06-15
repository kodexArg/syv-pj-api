"""Mutable working state threaded through the phases.

Each phase reads what earlier phases fixed and appends to `tags`. The pipeline
turns the final state into a domain `Character`.

Vault: #syv/pj/procedural · [[generacion-procedural]]
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..ports.catalog import CatalogProvider
from .rng import PortableRng


@dataclass
class GenState:
    rng: PortableRng
    catalog: CatalogProvider
    metadatos: dict = field(default_factory=dict)   # caller anchors for the prose

    # Phase 1 — affiliation
    faccion: str | None = None
    subfaccion_data: dict | None = None
    rango: str | None = None
    rango_data: dict | None = None
    rol_operativo: str | None = None
    edad_min: int | None = None
    edad_max: int | None = None

    # Phase 2 — identity
    genero: str = "otro"
    edad: int = 0
    nombre: str = ""
    sobrenombre: str | None = None

    # Phase 3 — attributes
    atributos: dict = field(default_factory=lambda: {"fis": 2, "tac": 2, "men": 2})

    # accumulated tags + phase 8 prose
    tags: list[str] = field(default_factory=list)
    historia: str | None = None
