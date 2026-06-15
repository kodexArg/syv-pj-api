"""género — resuelve el género del personaje (identidad 2.1).

Desarmado de `phase_2`. **Strategy**: 📥 desde parámetro, o ⚖️ probabilístico
(sorteo ponderado por `genero_pesos` de las reglas). No emite tag: alimenta
`identidad.genero`.

Vault: #syv/pj/generacion · [[generacion-procedural]] [[hoja-personaje]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder

CLAVE = "genero"


def resolver(builder: CharacterBuilder, parametros: dict, anterior: dict) -> None:
    elegido = parametros.get(CLAVE)
    if elegido is None:
        pesos = builder.catalog.reglas()["genero_pesos"]
        elegido = builder.rng.weighted_choice(list(pesos.items()), lambda kv: kv[1])[0]
    builder.genero = elegido
