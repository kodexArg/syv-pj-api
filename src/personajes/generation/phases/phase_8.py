"""Phase 8 — Prose: `historia` written by the prose port.

The single async boundary of the pipeline. Hands everything phases 1-7 fixed
(plus optional caller metadata) to a `ProseProvider`. Volatile until canonized.

Vault: #syv/pj/generacion · [[generacion-procedural]]
"""

from __future__ import annotations

from ...ports.prose import ProseContext, ProseProvider
from ..builder import CharacterBuilder


async def run(builder: CharacterBuilder, prose: ProseProvider) -> None:
    context = ProseContext(
        nombre=builder.nombre,
        genero=builder.genero,
        edad=builder.edad,
        faccion=builder.faccion,
        rango=builder.rango,
        tags=list(builder.tags),
        metadatos=dict(builder.metadatos),
    )
    builder.historia = await prose.write(context)
