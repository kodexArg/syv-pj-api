"""equipo — resuelve el material del personaje: arma · utilitario · vestidura
(fase 7, equipo).

Desarmado de la fase 7. **Strategy** ⚖️ probabilística por eje, con cuota
(`equipo_cuota`) y peso `peso_sorteo` **sesgado** hacia rol/facción/rango: ×4 por
`sesgo_rol`, ×4 por `sesgo_faccion`, ×3 por `sesgo_rango`. Ese sesgo es **el
mecanismo** que mantiene la unidad coherente con su rol (el tirador designado
recibe el fusil largo; el recluta, una carabina gastada). Tres ejes por
`subcategoria`: arma (exactamente una) · utilitario (0..N) · vestidura (0..1).

Vault: #syv/pj/generacion · [[generacion-procedural]] [[sistema-tags]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder

CLAVE = "equipo"


def _meets_requires(entry: dict, current: set[str]) -> bool:
    requires = entry.get("requires")
    if not requires:
        return True
    require_all = requires.get("require_all", [])
    require_any = requires.get("require_any", [])
    if any(t not in current for t in require_all):
        return False
    if require_any and not any(t in current for t in require_any):
        return False
    return True


def _weight(entry: dict, builder: CharacterBuilder) -> float:
    base = float(entry.get("peso_sorteo", 1))
    if builder.rol_operativo and builder.rol_operativo in entry.get("sesgo_rol", []):
        base *= 4
    if builder.faccion and builder.faccion in entry.get("sesgo_faccion", []):
        base *= 4
    if builder.rango and builder.rango in entry.get("sesgo_rango", []):
        base *= 3
    return base


def _axis(equipo: list[dict], sub: str, builder: CharacterBuilder, current: set[str]) -> list[dict]:
    return [
        e for e in equipo
        if e.get("subcategoria") == sub and _meets_requires(e, current)
    ]


def resolver(builder: CharacterBuilder, parametros: dict, anterior: dict) -> None:
    catalog, rng = builder.catalog, builder.rng
    cuota = catalog.reglas()["equipo_cuota"]
    equipo = catalog.categoria(CLAVE)
    current = set(builder.tags)

    # Main weapon — exactly one.
    armas = _axis(equipo, "arma", builder, current)
    if armas:
        arma = rng.weighted_choice(armas, lambda e: _weight(e, builder))
        builder.tags.append(f"{CLAVE}.arma.{arma['slug']}")

    # Utility — 0..N within quota.
    utils = _axis(equipo, "utilitario", builder, current)
    k_util = rng.randint(*cuota["utilitario"])
    for item in rng.weighted_sample(utils, lambda e: _weight(e, builder), k_util):
        builder.tags.append(f"{CLAVE}.utilitario.{item['slug']}")

    # Garment — 0..1.
    vest = _axis(equipo, "vestidura", builder, current)
    if vest and rng.randint(*cuota["vestidura"]) >= 1:
        prenda = rng.weighted_choice(vest, lambda e: _weight(e, builder))
        builder.tags.append(f"{CLAVE}.vestidura.{prenda['slug']}")
