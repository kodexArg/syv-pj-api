"""Phase 2 — Identity: gender, age, name, nickname.

Draws from the name deposits, honoring any age range Phase 1 imposed. Pure compute.

Vault: #syv/pj/generacion · [[generacion-procedural]] [[hoja-personaje]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder


def run(builder: CharacterBuilder) -> None:
    catalog, rng = builder.catalog, builder.rng
    reglas = catalog.reglas()

    # 2.1 Gender — weighted draw.
    pesos = reglas["genero_pesos"]
    builder.genero = rng.weighted_choice(list(pesos.items()), lambda kv: kv[1])[0]

    # 2.2 Age — uniform within the (possibly narrowed) range.
    default = reglas["edad_default"]
    low = builder.edad_min if builder.edad_min is not None else default["min"]
    high = builder.edad_max if builder.edad_max is not None else default["max"]
    builder.edad = rng.randint(low, high)

    # 2.3 Name — `{nombre} {apellido}` from the deposit for the gender.
    nombre, apodo = rng.choice(catalog.nombres(builder.genero))
    apellido = rng.choice(catalog.apellidos())
    builder.nombre = f"{nombre} {apellido}"

    # 2.4 Nickname — emitted with the configured probability, if the deposit has one.
    if apodo and rng.chance(reglas["sobrenombre_prob"]):
        builder.sobrenombre = apodo
