"""entrenamiento — resuelve los `entrenamiento.*` del personaje (fase 4.1).

Desarmado de la fase 4. **Strategy** en dos capas que se suman:

- ⚖️ **base por rango**: determinística — el rango implica un entrenamiento base
  (`entrenamiento_base_por_rango` de las reglas).
- 🎲 **extra por subfacción**: si la subfacción declara `sesgo_entrenamiento`,
  sortea uno más (la única tirada de este resolver).

Emite uno o dos tags `entrenamiento.<slug>`. La habilidad de la especialidad vive aparte,
en su propio resolver, para sostener "un parámetro = un resolver".

Vault: #syv/pj/generacion #syv/habilidades · [[generacion-procedural]] [[contratos]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder

CLAVE = "entrenamiento"


def resolver(builder: CharacterBuilder, parametros: dict, anterior: dict) -> None:
    reglas = builder.catalog.reglas()

    # 4.1 Base training implied by the rank (deterministic).
    base_por_rango = reglas["entrenamiento_base_por_rango"]
    if builder.rango in base_por_rango:
        builder.tags.append(f"{CLAVE}/{base_por_rango[builder.rango]}")

    # 4.1b A subfaction biases one extra training.
    if builder.subfaccion_data and builder.subfaccion_data.get("sesgo_entrenamiento"):
        extra = builder.rng.choice(builder.subfaccion_data["sesgo_entrenamiento"])
        builder.tags.append(f"{CLAVE}/{extra}")
