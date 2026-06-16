"""lealtad — resuelve la lealtad base a la propia facción (fase 6, vínculos).

Desarmado de la fase 6. **Strategy determinística** (no hay sorteo): la
generación pura siembra solo el piso de subordinación — la lealtad a la facción
propia. Aliados y némesis se ganan en campaña, no al nacer: ninguno se sortea
acá. Emite un tag `lealtad.<faccion>` (nada si el personaje no tiene facción).

Vault: #syv/pj/generacion #syv/pj/vinculos · [[generacion-procedural]] [[lealtad]] [[nemesis-y-aliados]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder

CLAVE = "lealtad"


def resolver(builder: CharacterBuilder, parametros: dict, anterior: dict) -> None:
    # 6.1 Base loyalty to the faction (deterministic).
    if builder.faccion:
        builder.tags.append(f"{CLAVE}/{builder.faccion}")
    # 6.2 Allies / nemeses are campaign-earned: none in pure generation.
