"""The 8-phase pipeline orchestrator.

Design pattern: **Director** of the Builder (GoF). It owns the phase *order* and
nothing else — it drives a `CharacterBuilder` through the phases, then asks it to
build. Phases 1-7 are pure and synchronous; the only `await` is the prose phase.
Returns a fully-formed ephemeral `Character` (slug null, history empty, not
canonized) plus the seed actually used.

Vault: #syv/pj/generacion #syv/pj/procedural · [[generacion-procedural]]
"""

from __future__ import annotations

import secrets

from ..domain.entities import Character
from ..ports.catalog import CatalogProvider
from ..ports.prose import ProseProvider
from .builder import CharacterBuilder
from .phases import (
    phase_3,  # attributes
    phase_4,  # training
    phase_5,  # aspects
    phase_6,  # bonds
    phase_7,  # equipment
    phase_8,  # prose
)
from .planner import Planner
from .rng import PortableRng


async def generate_character(
    *,
    catalog: CatalogProvider,
    prose_provider: ProseProvider,
    parametros: dict | None = None,
    faccion: str | None = None,
    rango: str | None = None,
    semilla: str | None = None,
    metadatos: dict | None = None,
) -> tuple[Character, str]:
    """Run the full pipeline. Returns `(ephemeral_character, seed_used)`.

    `parametros` is the open `{clave: valor}` bag the Planner uses to override
    defaults. `faccion`/`rango` are convenience kwargs folded into it (the bag
    wins on conflict). Phases 1-2 (affiliation + identity) are fully Planner-driven;
    phases 3-8 still run as the legacy modules until migrated.
    """
    parametros = dict(parametros or {})
    if faccion is not None:
        parametros.setdefault("faccion", faccion)
    if rango is not None:
        parametros.setdefault("rango", rango)

    seed = semilla if semilla is not None else secrets.token_hex(8)
    builder = CharacterBuilder(
        rng=PortableRng(seed),
        catalog=catalog,
        metadatos=metadatos or {},
    )

    # Phase 1 — affiliation: the Planner runs faccion → subfacción → rango → mando
    # → rol operativo, each resolver picking from-param / probabilistic / none.
    Planner().plan(builder, parametros)

    # Phases 2-7 — pure, reproducible by seed.
    phase_2.run(builder)  # identity
    phase_3.run(builder)  # attributes
    phase_4.run(builder)  # training
    phase_5.run(builder)  # aspects
    phase_6.run(builder)  # bonds
    phase_7.run(builder)  # equipment

    # Phase 8 — prose: the single async boundary.
    await phase_8.run(builder, prose_provider)  # prose

    return builder.to_character(), seed
