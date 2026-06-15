"""sobrenombre — resuelve el apodo del personaje (identidad 2.4).

Desarmado de `phase_2`. **Strategy**: 📥 desde parámetro, o 🎲 estocástico (el
apodo que ofreció el depósito de nombres, emitido con la probabilidad
`sobrenombre_prob`). Si el depósito no ofreció apodo, no hay sobrenombre.

Vault: #syv/pj/generacion · [[generacion-procedural]] [[hoja-personaje]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder

CLAVE = "sobrenombre"


def resolver(builder: CharacterBuilder, parametros: dict, anterior: dict) -> None:
    override = parametros.get(CLAVE)
    if override is not None:
        builder.sobrenombre = override
        return
    apodo = builder.apodo_deposito
    if apodo and builder.rng.chance(builder.catalog.reglas()["sobrenombre_prob"]):
        builder.sobrenombre = apodo
