"""Phase 8 — Prose: `historia` written by the prose port.

The single async boundary of the pipeline. Hands everything phases 1-7 fixed
(plus optional caller metadata) to a `ProseProvider`. Volatile until canonized.

Vault: #syv/pj/generacion · [[generacion-procedural]]
"""

from __future__ import annotations

from ...ports.prose import ProseContext, ProseProvider
from ..state import GenState


async def run(state: GenState, prose: ProseProvider) -> None:
    context = ProseContext(
        nombre=state.nombre,
        genero=state.genero,
        edad=state.edad,
        faccion=state.faccion,
        rango=state.rango,
        tags=list(state.tags),
        metadatos=dict(state.metadatos),
    )
    state.historia = await prose.write(context)
