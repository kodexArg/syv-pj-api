"""CharacterBuilder — the mutable draft assembled across the 8 phases.

Design pattern: **Builder** (GoF). This is NOT the character sheet — it is the
work-in-progress draft. Each phase is a *director step* that reads what earlier
phases fixed and writes its piece (structured fields and/or drawn `tags`). When
all phases ran, `to_character()` is the *build step*: it folds the draft into the
immutable domain `Character`, dropping the auxiliary scaffolding (`*_data`,
`edad_min/max`, `catalog`, `rng`) that never belongs on the sheet.

"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..domain.entities import Attributes, Character, Identity, Metadata
from ..domain.tags import dedupe_last_wins
from ..ports.catalog import CatalogProvider
from ..util import now_iso
from .rng import PortableRng


@dataclass
class CharacterBuilder:
    rng: PortableRng
    catalog: CatalogProvider
    metadatos: dict = field(default_factory=dict)   # caller anchors for the prose

    # Phase 1 — affiliation
    faccion: str | None = None
    subfaccion_data: dict | None = None
    rango: str | None = None
    rango_data: dict | None = None
    especialidad: str | None = None            # tactical specialty slug (matches sesgo lists)
    especialidad_nombre: str | None = None     # its display name → identidad.especialidad
    edad_min: int | None = None
    edad_max: int | None = None

    # Phase 2 — identity
    genero: str = "otro"
    edad: int = 0
    nombre: str = ""
    sobrenombre: str | None = None
    apodo_deposito: str | None = None   # nickname offered by the name deposit (transient)

    # Phase 3 — attributes
    atributos: dict = field(default_factory=lambda: {"cuerpo": 2, "mente": 2, "alma": 2})

    # Phase 4 — training   — empty: output goes entirely to `tags`
    # Phase 5 — aspects    — empty: output goes entirely to `tags`
    # Phase 6 — bonds      — empty: output goes entirely to `tags`
    # Phase 7 — equipment  — empty: output goes entirely to `tags`

    # Shared sink for phases 1-7 (drawn tags accumulate here)
    tags: list[str] = field(default_factory=list)

    # Phase 8 — prose
    historia: str | None = None

    def snapshot(self) -> dict:
        """The functional **handoff**: a dict of everything resolved so far, which
        the Planner hands from one phase to the next (`anterior`). Excludes the
        inputs (`rng`, `catalog`); `tags` is copied so the handoff is not aliased.
        """
        datos = {k: v for k, v in self.__dict__.items() if k not in ("rng", "catalog")}
        datos["tags"] = list(self.tags)
        return datos

    def to_character(self) -> Character:
        """Build step: fold the finished draft into an ephemeral `Character`.

        Ephemeral = no slug and not canonized yet; `history` starts empty.
        """
        now = now_iso()
        return Character(
            identity=Identity(
                name=self.nombre,
                gender=self.genero,
                age=self.edad,
                slug=None,                 # ephemerals have no slug until canonized
                nickname=self.sobrenombre,
                specialty=self.especialidad_nombre,   # None if no specialty; vocation lives in the rango
                role=(self.rango_data or {}).get("nombre"),  # human reading of the rango tag
            ),
            attributes=Attributes(**self.atributos),
            metadata=Metadata(creado_en=now, canonizado_en=None, ultima_actualizacion=now),
            tags=dedupe_last_wins(self.tags),
            story=self.historia,
            history=[],
            extras=None,
        )
