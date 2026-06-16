"""especialidad — resuelve la especialidad táctica del personaje (prioridad 5).

Desarmado del viejo `phase_1`. La **vocación de pertenencia** (lo que el personaje
*es*: soldado, sacerdote, puntero, paria) la da el **rango**; esta fase resuelve la
**especialidad** opcional (lo que *hace* tácticamente: fusilero, médico, inquisidor,
exorcista). **Strategy** con pool intercambiable:

- 🎯 **pool de subfacción**: si el personaje tiene subfacción con pool propio,
  ese gana (la Inquisición sortea inquisidores y cazadores; los Curatores,
  médicos) — la intrincación de la Iglesia vive acá.
- 🎯 **pool de facción**: si no, el pool general de la facción.
- 🚫 **sin especialidad**: el pool incluye `sin_especialidad` (no toda unidad lleva
  especialidad); y una facción sin pool (un paria) nunca recibe una. La identidad
  la sigue dando el rango — nunca queda como "ciudadano".

Cada pool suma 100%. Si sale `sin_especialidad`, no se agrega tag; si no, el slug ya
es el tag completo (`especialidad/combate/tirador`, `especialidad/paranormal/exorcista`,
…). El `nombre` del pick alimenta `identidad.especialidad` (campo narrativo).

Vault: #syv/pj/generacion #syv/habilidades · [[generacion-procedural]] [[sistema-tags]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder

CLAVE = "especialidad"
_SIN_ESPECIALIDAD = "sin_especialidad"


def resolver(builder: CharacterBuilder, parametros: dict, anterior: dict) -> None:
    pools = builder.catalog.especialidades()
    sub = builder.subfaccion_data
    sub_slug = sub["slug"] if sub else None

    pool = pools.get(sub_slug) or pools.get(builder.faccion)
    if not pool:
        return

    pick = builder.rng.weighted_choice(pool, lambda r: r.get("probabilidad", 0))
    if pick["slug"] == _SIN_ESPECIALIDAD:
        return
    builder.especialidad = pick["slug"]
    builder.especialidad_nombre = pick.get("nombre")
    builder.tags.append(pick["slug"])
