"""rol operativo — resuelve la profesión/función del personaje (prioridad 5).

Desarmado de `phase_1`. El juego es de combate, detective y paranormal, así que
casi ninguna profesión queda excluida. **Strategy** con pool intercambiable:

- 🎯 **pool de subfacción**: si el personaje tiene subfacción con pool propio,
  ese gana (la Inquisición sortea inquisidores y cazadores; los Curatores,
  médicos) — la intrincación de la Iglesia vive acá.
- 🎯 **pool de facción**: si no, el pool general de la facción.
- 🚫 **sin rol**: el pool incluye `sin_rol` (rango plano); y una facción sin pool
  (un paria) nunca recibe rol.

Cada pool suma 100%. Si sale `sin_rol`, no se agrega nada; si no, el slug ya es el
tag completo (`rol.combate.tirador`, `rol.paranormal.exorcista`, …).

Vault: #syv/pj/generacion #syv/habilidades · [[generacion-procedural]] [[sistema-tags]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder

CLAVE = "rol"
_SIN_ROL = "sin_rol"


def resolver(builder: CharacterBuilder, parametros: dict, anterior: dict) -> None:
    pools = builder.catalog.roles()
    sub = builder.subfaccion_data
    sub_slug = sub["slug"] if sub else None

    pool = pools.get(sub_slug) or pools.get(builder.faccion)
    if not pool:
        return

    elegido = builder.rng.weighted_choice(pool, lambda r: r.get("probabilidad", 0))["slug"]
    if elegido == _SIN_ROL:
        return
    builder.rol_operativo = elegido
    builder.tags.append(elegido)
