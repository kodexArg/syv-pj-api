"""atributos — resuelve cuerpo · mente · alma (fase 3, atributos).

Desarmado de la fase 3. **Strategy**: 📥 desde parámetro (el cliente fija el
mapa `{cuerpo, mente, alma}`), o ⚖️ determinística — la tabla `atributos_base` del
rango ya resuelto manda; sin rango conocido cae al *baseline* del ciudadano.
Sin azar: alimenta `atributos`, no emite tag.

Vault: #syv/pj/atributos · [[atributos]] [[generacion-procedural]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder

CLAVE = "atributos"

_BASELINE = {"cuerpo": 2, "mente": 2, "alma": 2}


def resolver(builder: CharacterBuilder, parametros: dict, anterior: dict) -> None:
    override = parametros.get(CLAVE)
    if override is not None:
        builder.atributos = dict(override)
    elif builder.rango_data and builder.rango_data.get("atributos_base"):
        builder.atributos = dict(builder.rango_data["atributos_base"])
    else:
        builder.atributos = dict(_BASELINE)
