"""Phase 5 — Aspects: aspecto.* (mechanically active character) and rasgo.*.

Quota by rank, weighted by `peso_narrativo`, respecting `requires`/`excluye` and
biased by age. Campaign states (salud/moral/mental) are NOT drawn at birth; the
only fixed state is `estado.disponible`.

Vault: #syv/pj/generacion #syv/contratos · [[generacion-procedural]] [[contratos]] [[sistema-tags]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder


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


def run(builder: CharacterBuilder) -> None:
    catalog, rng = builder.catalog, builder.rng
    reglas = catalog.reglas()

    cuota_por_rango = reglas["aspecto_cuota_por_rango"]
    low, high = cuota_por_rango.get(builder.rango, cuota_por_rango["default"])
    target = rng.randint(low, high)

    current = set(builder.tags)
    pool = [a for a in catalog.categoria("aspecto") if _eligible(a, builder, current)]

    for _ in range(target):
        if not pool:
            break
        pick = rng.weighted_choice(pool, lambda a: a.get("peso_narrativo", 1))
        pick_tag = f"aspecto.{pick['slug']}"
        builder.tags.append(pick_tag)
        current.add(pick_tag)
        # Drop the pick and anything mutually exclusive with it.
        pool = [
            a for a in pool
            if a["slug"] != pick["slug"]
            and f"aspecto.{a['slug']}" not in pick.get("excluye", [])
            and pick_tag not in a.get("excluye", [])
        ]

    # 5.2 Physical traits — cosmetic, low quota.
    if rng.chance(reglas["rasgo_prob"]):
        rasgos = catalog.categoria("rasgo")
        if rasgos:
            rasgo = rng.weighted_choice(rasgos, lambda r: r.get("peso_narrativo", 1))
            builder.tags.append(f"rasgo.{rasgo['slug']}")

    # 5.3 Operative state — deterministic.
    builder.tags.append("estado.disponible")
