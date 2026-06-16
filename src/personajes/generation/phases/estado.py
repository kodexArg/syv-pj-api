"""estado — resuelve el estado operativo del personaje (fase 5.3).

Desarmado de la fase 5. **Strategy determinística** (no hay sorteo): los estados
de campaña (salud/moral/mental) NO se sortean al nacer; el único estado fijo del
personaje recién generado es `estado.disponible`. Siempre presente.

Vault: #syv/pj/generacion #syv/contratos · [[generacion-procedural]] [[contratos]] [[sistema-tags]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder

CLAVE = "estado"


def resolver(builder: CharacterBuilder, parametros: dict, anterior: dict) -> None:
    builder.tags.append(f"{CLAVE}/disponible")
