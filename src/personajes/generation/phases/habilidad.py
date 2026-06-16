"""habilidad — resuelve la `habilidad.*` que implica el rol (fase 4.2).

Desarmado de la fase 4. **Strategy determinística** (no hay sorteo): el rol
operativo ya resuelto dicta la habilidad vía `habilidad_por_rol` de las reglas.
Un personaje sin rol (rango plano, paria) no lleva habilidad.

Emite un tag `habilidad.<slug>`.

Vault: #syv/pj/generacion #syv/habilidades · [[generacion-procedural]] [[contratos]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder

CLAVE = "habilidad"


def resolver(builder: CharacterBuilder, parametros: dict, anterior: dict) -> None:
    habilidad_por_rol = builder.catalog.reglas()["habilidad_por_rol"]
    if builder.rol_operativo in habilidad_por_rol:
        builder.tags.append(f"{CLAVE}/{habilidad_por_rol[builder.rol_operativo]}")
