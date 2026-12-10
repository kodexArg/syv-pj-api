"""subfacción — resuelve la subfacción del personaje (prioridad 2 de la afiliación).

Desarmado de `phase_1`. **Strategy** condicional a la facción ya resuelta:

- 📥 **desde parámetro**: el cliente la fijó (override).
- ⚖️ **probabilístico**: sorteo ponderado entre las subfacciones cuyo
  `faccion_padre` es (o incluye, si es compartida) la facción del personaje
  (cada tabla suma 100%; una subfacción con probabilidad 0 solo entra provista).
- 🚫 **ninguna**: si la facción no documenta ramas internas (Gremio, menores),
  el personaje no lleva subfacción — y eso es correcto.

Fija `builder.subfaccion_data` (lo consumen fases posteriores) y agrega el tag
`subfaccion.<slug>`.

"""

from __future__ import annotations

from ...domain.catalog import parents_of
from ..builder import CharacterBuilder

CLAVE = "subfaccion"


def resolver(builder: CharacterBuilder, parametros: dict, anterior: dict) -> None:
    compatibles = [
        s for s in builder.catalog.subfacciones()
        if builder.faccion in parents_of(s)
    ]
    elegida = parametros.get(CLAVE)
    if elegida is not None:
        sub = next((s for s in compatibles if s["slug"] == elegida), None)
    elif compatibles:
        sub = builder.rng.weighted_choice(compatibles, lambda s: s.get("probabilidad", 0))
    else:
        sub = None

    if sub is None:
        return
    builder.subfaccion_data = sub
    builder.tags.append(f"{CLAVE}/{sub['slug']}")
