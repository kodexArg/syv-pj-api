"""fenotipo — ancestry, skin tone and washed hair colour (phase 2, identity).

Not free chance: the faction weights the ancestry (`fenotipo_por_faccion`), the
ancestry weights the skin (`fenotipo_ascendencias`) and the skin weights the hair
(`fenotipo_pelo`), always a natural tone. Emits three tags: `ascendencia/<slug>`,
`piel/<slug>`, `pelo/<slug>`. Pinned values replace the draw and the rest is drawn to
fit them; an impossible pin raises `FenotipoImposible`. A faction without an entry
gets only its pinned tags (left to the render).

Appearance only: it never touches attributes, rank, specialty or loyalty. Draws use a
seed derived from the character's own, so adding this phase does not shift any other
draw of the same seed.
"""

from __future__ import annotations

from ...domain import fenotipo
from ..builder import CharacterBuilder
from ..rng import PortableRng

CLAVE = "fenotipo"
CATEGORIAS = ("ascendencia", "piel", "pelo")


def resolver(builder: CharacterBuilder, parametros: dict, anterior: dict) -> None:
    reglas = builder.catalog.reglas()
    # A faction may replace the hair table of some skins (fenotipo_pelo_por_faccion).
    propias = reglas.get("fenotipo_pelo_por_faccion", {}).get(builder.faccion, {})
    pelo_por_piel = {**reglas["fenotipo_pelo"], **propias}
    fijos = {c: parametros[c] for c in CATEGORIAS if parametros.get(c)}
    pesos_faccion = reglas.get("fenotipo_por_faccion", {}).get(builder.faccion)
    if not pesos_faccion:
        fenotipo.validar_suelto(pelo_por_piel, fijos.get("piel"), fijos.get("pelo"))
        builder.tags.extend(f"{c}/{fijos[c]}" for c in CATEGORIAS if c in fijos)
        return

    rng = PortableRng(f"{builder.rng.seed}:{CLAVE}")
    valores = fenotipo.sortear(
        lambda pesos: rng.weighted_choice(list(pesos.items()), lambda kv: kv[1])[0],
        pesos_faccion,
        reglas["fenotipo_ascendencias"],
        pelo_por_piel,
        fijos,
    )
    builder.tags.extend(f"{c}/{v}" for c, v in zip(CATEGORIAS, valores, strict=True))
