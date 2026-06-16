"""mando — resuelve si el personaje ejerce mando (prioridad 4 de la afiliación).

Desarmado de `phase_1`. **Strategy determinística** (no hay sorteo): el rango ya
fijado dicta el mando. Un rango con campo `mando` ejerce mando sobre ese ámbito;
los rangos de tropa o los planos no llevan ninguno.

Agrega el tag `mando.<scope>` (p. ej. `mando.escuadra`, `mando.diocesis`).

Vault: #syv/pj/generacion · [[generacion-procedural]] [[diegesis]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder

CLAVE = "mando"


def resolver(builder: CharacterBuilder, parametros: dict, anterior: dict) -> None:
    rango_data = builder.rango_data
    if rango_data and (scope := rango_data.get("mando")):
        builder.tags.append(f"{CLAVE}/{scope}")
