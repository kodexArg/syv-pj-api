"""Phase 4 — Training: entrenamiento.* and habilidad.*.

A deterministic base by rank, a subfaction-biased extra, and the skill the
operative role implies. First layer of drawn tags.

Vault: #syv/pj/generacion #syv/habilidades · [[generacion-procedural]] [[contratos]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder


def run(builder: CharacterBuilder) -> None:
    catalog, rng = builder.catalog, builder.rng
    reglas = catalog.reglas()

    # 4.1 Base training implied by the rank (deterministic).
    base_por_rango = reglas["entrenamiento_base_por_rango"]
    if builder.rango in base_por_rango:
        builder.tags.append(f"entrenamiento.{base_por_rango[builder.rango]}")

    # 4.1b A subfaction biases one extra training.
    if builder.subfaccion_data and builder.subfaccion_data.get("sesgo_entrenamiento"):
        extra = rng.choice(builder.subfaccion_data["sesgo_entrenamiento"])
        builder.tags.append(f"entrenamiento.{extra}")

    # 4.2 Skill implied by the operative role (deterministic).
    habilidad_por_rol = reglas["habilidad_por_rol"]
    if builder.rol_operativo in habilidad_por_rol:
        builder.tags.append(f"habilidad.{habilidad_por_rol[builder.rol_operativo]}")
