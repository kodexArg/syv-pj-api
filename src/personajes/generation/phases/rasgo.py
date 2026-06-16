"""rasgo — resuelve el `rasgo.*` físico cosmético del personaje (fase 5.2).

Desarmado de la fase 5. **Strategy** 🎲 estocástica de cuota baja: con
probabilidad `rasgo_prob`, sortea un rasgo ponderado por `peso_narrativo`. Es
cosmético — no condiciona mecánica. Si no acierta el `chance`, no hay rasgo.

Vault: #syv/pj/generacion #syv/contratos · [[generacion-procedural]] [[contratos]] [[sistema-tags]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder

CLAVE = "rasgo"


def resolver(builder: CharacterBuilder, parametros: dict, anterior: dict) -> None:
    catalog, rng = builder.catalog, builder.rng
    if not rng.chance(catalog.reglas()["rasgo_prob"]):
        return
    rasgos = catalog.categoria(CLAVE)
    if not rasgos:
        return
    rasgo = rng.weighted_choice(rasgos, lambda r: r.get("peso_narrativo", 1))
    builder.tags.append(f"{CLAVE}/{rasgo['slug']}")
