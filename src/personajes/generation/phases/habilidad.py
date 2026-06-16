"""habilidad — resuelve la `habilidad.*` que implica la especialidad (fase 4.2).

Desarmado de la fase 4. **Strategy determinística** (no hay sorteo): la especialidad
ya resuelta dicta la habilidad vía `habilidad_por_especialidad` de las reglas.
Un personaje sin especialidad (rango plano, paria) no lleva habilidad.

Emite un tag `habilidad.<slug>`.

Vault: #syv/pj/generacion #syv/habilidades · [[generacion-procedural]] [[contratos]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder

CLAVE = "habilidad"


def resolver(builder: CharacterBuilder, parametros: dict, anterior: dict) -> None:
    habilidad_por_especialidad = builder.catalog.reglas()["habilidad_por_especialidad"]
    if builder.especialidad in habilidad_por_especialidad:
        builder.tags.append(f"{CLAVE}/{habilidad_por_especialidad[builder.especialidad]}")
