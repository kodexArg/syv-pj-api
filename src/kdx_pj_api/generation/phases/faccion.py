"""facción — resuelve la facción del personaje (prioridad 1 de la afiliación).

Desarmado del viejo `phase_1`. Aquí vive la **Strategy** de la facción: el valor
sale de una de varias políticas intercambiables —

- 📥 **desde parámetro**: el cliente la fijó explícitamente (override del default).
- ⚖️ **probabilístico**: sorteo ponderado por la tabla de `probabilidad` del
  catálogo (totaliza 100%) — la política activa hoy.
- 🎲 **estocástico**: sorteo uniforme (degrada acá si una facción no declara peso).

Sea cual sea la política, el efecto es el mismo: fija `builder.faccion` y agrega
el tag `faccion.<slug>`. El sorteo lee del puerto de catálogo, así que *dónde* y
*cómo* se guardan las facciones es decisión del adapter, no de este resolver.

Vault: #syv/pj/generacion · [[generacion-procedural]] [[diegesis]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder

CLAVE = "faccion"


def resolver(builder: CharacterBuilder, parametros: dict, anterior: dict) -> None:
    elegida = parametros.get(CLAVE)
    if elegida is None:
        elegida = _probabilistico(builder)
    builder.faccion = elegida
    builder.tags.append(f"{CLAVE}.{elegida}")


def _probabilistico(builder: CharacterBuilder) -> str:
    """⚖️ Sorteo ponderado por la `probabilidad` (suma 100%) del catálogo."""
    facciones = builder.catalog.facciones()
    elegida = builder.rng.weighted_choice(facciones, lambda f: f.get("probabilidad", 0))
    return elegida["slug"]
