"""Phase 4 — Training: entrenamiento.* and habilidad.*.

A deterministic base by rank, a subfaction-biased extra, and the skill the
operative role implies. First layer of drawn tags.

Vault: #syv/pj/generacion #syv/habilidades · [[generacion-procedural]] [[contratos]]
"""

from __future__ import annotations

from ..state import GenState


def run(state: GenState) -> None:
    catalog, rng = state.catalog, state.rng
    reglas = catalog.reglas()

    # 4.1 Base training implied by the rank (deterministic).
    base_por_rango = reglas["entrenamiento_base_por_rango"]
    if state.rango in base_por_rango:
        state.tags.append(f"entrenamiento.{base_por_rango[state.rango]}")

    # 4.1b A subfaction biases one extra training.
    if state.subfaccion_data and state.subfaccion_data.get("sesgo_entrenamiento"):
        extra = rng.choice(state.subfaccion_data["sesgo_entrenamiento"])
        state.tags.append(f"entrenamiento.{extra}")

    # 4.2 Skill implied by the operative role (deterministic).
    habilidad_por_rol = reglas["habilidad_por_rol"]
    if state.rol_operativo in habilidad_por_rol:
        state.tags.append(f"habilidad.{habilidad_por_rol[state.rol_operativo]}")
