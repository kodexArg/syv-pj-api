"""nombre — resuelve el nombre completo del personaje (identidad 2.3).

Desarmado de `phase_2`. **Strategy**: 📥 desde parámetro (p. ej. `nombre="María
Sosa"`), o 🎲 estocástico (`{nombre} {apellido}` desde los depósitos según el
género ya resuelto). Deja el apodo ofrecido por el depósito en
`builder.apodo_deposito` para que lo consuma el resolver de sobrenombre.

Vault: #syv/pj/generacion · [[generacion-procedural]] [[hoja-personaje]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder

CLAVE = "nombre"


def resolver(builder: CharacterBuilder, parametros: dict) -> None:
    override = parametros.get(CLAVE)
    if override is not None:
        builder.nombre = override
        builder.apodo_deposito = None
        return
    nombre, apodo = builder.rng.choice(builder.catalog.nombres(builder.genero))
    apellido = builder.rng.choice(builder.catalog.apellidos())
    builder.nombre = f"{nombre} {apellido}"
    builder.apodo_deposito = apodo
