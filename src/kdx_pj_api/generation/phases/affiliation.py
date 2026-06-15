"""Phase 1 — Affiliation: faction, subfaction, rank, command, operative role.

Situates the character in the chain of subordination. Sets the constraints
(age range) that Phase 2 must respect. Pure compute.

Vault: #syv/pj/generacion · [[generacion-procedural]] [[diegesis]]
"""

from __future__ import annotations

from ..state import GenState


def run(state: GenState) -> None:
    catalog, rng = state.catalog, state.rng

    # 1.1 Faction — provided, or uniform among canonical factions.
    if state.faccion is None:
        state.faccion = rng.choice([f["slug"] for f in catalog.facciones()])
    state.tags.append(f"faccion.{state.faccion}")

    # 1.2 Subfaction — at least one compatible with the faction.
    compatibles = [s for s in catalog.subfacciones() if s.get("faccion_padre") == state.faccion]
    if compatibles:
        sub = rng.choice(compatibles)
        state.subfaccion_data = sub
        state.tags.append(f"subfaccion.{sub['slug']}")

    # 1.3 Rank — provided, or weighted among the drawable ranks.
    rangos = {r["slug"]: r for r in catalog.rangos()}
    if state.rango is None:
        pool = [r for r in catalog.rangos() if r.get("sorteable")]
        state.rango = rng.weighted_choice(pool, lambda r: r.get("peso_sorteo", 1))["slug"]
    state.rango_data = rangos.get(state.rango)
    state.tags.append(f"rango.{state.rango}")

    rango_data = state.rango_data
    if rango_data:
        # 1.4 Command — some ranks imply it; the mando tag is stored whole.
        if rango_data.get("implica_mando") and rango_data.get("mando_default"):
            state.tags.append(rango_data["mando_default"])

        # 1.5 Operative role — deterministic map from rank, no draw.
        if rango_data.get("rol_operativo"):
            state.rol_operativo = rango_data["rol_operativo"]
            state.tags.append(state.rol_operativo)

        # 1.6 Constraints handed to Phase 2.
        state.edad_min = rango_data.get("edad_min")
        state.edad_max = rango_data.get("edad_max")
