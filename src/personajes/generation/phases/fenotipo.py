"""fenotipo — ancestry, skin tone and hair colour (phase 2, identity).

Not free chance: the faction weights the ancestry (`fenotipo_por_faccion`) and the
ancestry weights skin and hair (`fenotipo_ascendencias`). Emits three tags:
`ascendencia/<slug>`, `piel/<slug>`, `pelo/<slug>`. A faction without an entry gets
no phenotype (left to the render).

Appearance only: it never touches attributes, rank, specialty or loyalty. Draws use a
seed derived from the character's own, so adding this phase does not shift any other
draw of the same seed.
"""

from __future__ import annotations

from ..builder import CharacterBuilder
from ..rng import PortableRng

CLAVE = "fenotipo"


def _pick(rng: PortableRng, pesos: dict[str, int]) -> str:
    return rng.weighted_choice(list(pesos.items()), lambda kv: kv[1])[0]


def resolver(builder: CharacterBuilder, parametros: dict, anterior: dict) -> None:
    reglas = builder.catalog.reglas()
    pesos_faccion = reglas.get("fenotipo_por_faccion", {}).get(builder.faccion)
    if not pesos_faccion:
        return

    rng = PortableRng(f"{builder.rng.seed}:{CLAVE}")
    ascendencia = parametros.get("ascendencia") or _pick(rng, pesos_faccion)
    tabla = reglas["fenotipo_ascendencias"][ascendencia]
    builder.tags.extend([
        f"ascendencia/{ascendencia}",
        f"piel/{_pick(rng, tabla['piel'])}",
        f"pelo/{_pick(rng, tabla['pelo'])}",
    ])
