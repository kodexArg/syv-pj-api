"""rango — resuelve el rango del personaje (prioridad 3 de la afiliación).

Desarmado de `phase_1`. Cada facción tiene su **propia escalera** (jerarquías
distintas: el Ejército y la Iglesia son hondos; un paria es plano). **Strategy**:

- 📥 **desde parámetro**: el cliente fijó el rango (override; el tag se emite aun
  si el slug no está en el catálogo, p. ej. en tests de contrato).
- ⚖️ **probabilístico**: sorteo ponderado en la escalera de la facción del
  personaje (cada escalera suma 100%).

Fija `builder.rango` y `builder.rango_data` (la fase 3 lee `atributos_base`), y
entrega `edad_min`/`edad_max` a la fase 2. Agrega el tag `rango.<slug>`.

Vault: #syv/pj/atributos · [[atributos]] [[generacion-procedural]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder

CLAVE = "rango"


def resolver(builder: CharacterBuilder, parametros: dict, anterior: dict) -> None:
    por_slug = {r["slug"]: r for r in builder.catalog.rangos()}
    elegido = parametros.get(CLAVE)

    if elegido is None:
        escalera = [r for r in por_slug.values() if r.get("faccion") == builder.faccion]
        if escalera:
            elegido = builder.rng.weighted_choice(
                escalera, lambda r: r.get("probabilidad", 0)
            )["slug"]

    if elegido is None:
        return

    builder.rango = elegido
    builder.rango_data = por_slug.get(elegido)
    builder.tags.append(f"{CLAVE}/{elegido}")

    if builder.rango_data:
        builder.edad_min = builder.rango_data.get("edad_min")
        builder.edad_max = builder.rango_data.get("edad_max")
