"""The 8-phase pipeline orchestrator.

Runs the phases in strict order (generacion-procedural). Phases 1-7 are pure and
synchronous; the only `await` is the prose phase. Returns a fully-formed ephemeral
`Character` (slug null, history empty, not canonized) plus the seed actually used.

Vault: #syv/pj/generacion #syv/pj/procedural · [[generacion-procedural]]
"""

from __future__ import annotations

import secrets

from ..domain.entities import Attributes, Character, Identity, Metadata
from ..domain.tags import dedupe_last_wins
from ..ports.catalog import CatalogProvider
from ..ports.prose import ProseProvider
from ..util import now_iso
from .phases import (
    affiliation,
    aspects,
    attributes,
    bonds,
    equipment,
    identity,
    prose,
    training,
)
from .rng import PortableRng
from .state import GenState


async def generate_character(
    *,
    catalog: CatalogProvider,
    prose_provider: ProseProvider,
    faccion: str | None = None,
    rango: str | None = None,
    semilla: str | None = None,
    metadatos: dict | None = None,
) -> tuple[Character, str]:
    """Run the full pipeline. Returns `(ephemeral_character, seed_used)`."""
    seed = semilla if semilla is not None else secrets.token_hex(8)
    state = GenState(
        rng=PortableRng(seed),
        catalog=catalog,
        metadatos=metadatos or {},
        faccion=faccion,
        rango=rango,
    )

    # Phases 1-7 — pure, reproducible by seed.
    affiliation.run(state)
    identity.run(state)
    attributes.run(state)
    training.run(state)
    aspects.run(state)
    bonds.run(state)
    equipment.run(state)

    # Phase 8 — prose: the single async boundary.
    await prose.run(state, prose_provider)

    now = now_iso()
    character = Character(
        identity=Identity(
            name=state.nombre,
            gender=state.genero,
            age=state.edad,
            slug=None,                 # ephemerals have no slug until canonized
            nickname=state.sobrenombre,
            role="ciudadano",
        ),
        attributes=Attributes(**state.atributos),
        metadata=Metadata(creado_en=now, canonizado_en=None, ultima_actualizacion=now),
        tags=dedupe_last_wins(state.tags),
        story=state.historia,
        history=[],
        extras=None,
    )
    return character, seed
