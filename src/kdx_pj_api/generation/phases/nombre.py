"""nombre — resuelve el nombre completo del personaje (identidad 2.3).

Desarmado de `phase_2`. **Strategy**: 📥 desde parámetro (p. ej. `nombre="María
Sosa"`), o 🎲 estocástico (`{nombre} {apellido}` desde los depósitos según el
género ya resuelto). El apodo se sortea ⚖️ ponderado entre los
`apodos_patrones` de la entrada (pesos suman 1.0) y su `ejemplo` queda en
`builder.apodo_deposito` para que lo consuma el resolver de sobrenombre.

Vault: #syv/pj/generacion · [[generacion-procedural]] [[hoja-personaje]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder

CLAVE = "nombre"


def resolver(builder: CharacterBuilder, parametros: dict, anterior: dict) -> None:
    override = parametros.get(CLAVE)
    if override is not None:
        builder.nombre = override
        builder.apodo_deposito = None
        return
    entrada = builder.rng.choice(builder.catalog.nombres(builder.genero))
    apellido = builder.rng.choice(builder.catalog.apellidos())
    builder.nombre = f"{entrada['nombre']} {apellido}"

    patrones = entrada.get("apodos_patrones") or []
    if patrones:
        patron = builder.rng.weighted_choice(patrones, lambda p: p.get("peso", 0))
        builder.apodo_deposito = patron.get("ejemplo")
    else:
        builder.apodo_deposito = None
