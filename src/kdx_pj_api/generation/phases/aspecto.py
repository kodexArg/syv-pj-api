"""aspecto — resuelve los `aspecto.*` que hacen mecánicamente activo al personaje
(fase 5.1).

Desarmado de la fase 5. **Strategy** ⚖️ probabilística con cuota: sortea hasta la
cuota del rango (`aspecto_cuota_por_rango`), ponderando por `peso_narrativo` y
honrando `requires`/`excluye` y `requiere_edad_min`. La tirada es el motor que
da carácter a la unidad sin romper sus restricciones; cada elección descarta los
mutuamente excluyentes. El `rasgo` cosmético y el `estado` operativo viven en sus
propios resolvers (un parámetro = un resolver).

Vault: #syv/pj/generacion #syv/contratos · [[generacion-procedural]] [[contratos]] [[sistema-tags]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder

CLAVE = "aspecto"


def _meets_requires(entry: dict, current: set[str]) -> bool:
    requires = entry.get("requires")
    if not requires:
        return True
    require_all = requires.get("require_all", [])
    require_any = requires.get("require_any", [])
    if any(t not in current for t in require_all):
        return False
    if require_any and not any(t in current for t in require_any):
        return False
    return True


def _eligible(entry: dict, builder: CharacterBuilder, current: set[str]) -> bool:
    if builder.edad < entry.get("requiere_edad_min", 0):
        return False
    if any(t in current for t in entry.get("excluye", [])):
        return False
    return _meets_requires(entry, current)


def resolver(builder: CharacterBuilder, parametros: dict, anterior: dict) -> None:
    catalog, rng = builder.catalog, builder.rng
    cuota_por_rango = catalog.reglas()["aspecto_cuota_por_rango"]
    low, high = cuota_por_rango.get(builder.rango, cuota_por_rango["default"])
    target = rng.randint(low, high)

    current = set(builder.tags)
    pool = [a for a in catalog.categoria(CLAVE) if _eligible(a, builder, current)]

    for _ in range(target):
        if not pool:
            break
        pick = rng.weighted_choice(pool, lambda a: a.get("peso_narrativo", 1))
        pick_tag = f"{CLAVE}.{pick['slug']}"
        builder.tags.append(pick_tag)
        current.add(pick_tag)
        # Drop the pick and anything mutually exclusive with it.
        pool = [
            a for a in pool
            if a["slug"] != pick["slug"]
            and f"{CLAVE}.{a['slug']}" not in pick.get("excluye", [])
            and pick_tag not in a.get("excluye", [])
        ]
