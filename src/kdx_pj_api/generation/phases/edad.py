"""edad — resuelve la edad del personaje (identidad 2.2).

Desarmado de `phase_2`. **Strategy**: 📥 desde parámetro, o 🎲 estocástico
(uniforme dentro del rango que el rango/rank impuso en la fase 1, o el rango por
defecto de las reglas). Alimenta `identidad.edad`.

Vault: #syv/pj/generacion · [[generacion-procedural]] [[hoja-personaje]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder

CLAVE = "edad"


def resolver(builder: CharacterBuilder, parametros: dict) -> None:
    override = parametros.get(CLAVE)
    if override is not None:
        builder.edad = int(override)
        return
    default = builder.catalog.reglas()["edad_default"]
    low = builder.edad_min if builder.edad_min is not None else default["min"]
    high = builder.edad_max if builder.edad_max is not None else default["max"]
    builder.edad = builder.rng.randint(low, high)
