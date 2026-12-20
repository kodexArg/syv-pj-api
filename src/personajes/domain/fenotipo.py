"""Phenotype rules — which ancestry, skin and washed hair can go together (stdlib only).

Ancestry weights the skin (`fenotipo_ascendencias`) and the skin weights the hair
(`fenotipo_pelo`). Hair is washed: only the natural tones a skin table names, never a
dye or grey. Beard and moustache carry no colour of their own: they use the hair's.
"""

from __future__ import annotations

from collections.abc import Callable

Pick = Callable[[dict[str, int]], str]


class FenotipoImposible(Exception):
    """A pinned ancestry, skin or hair the phenotype rules cannot produce."""


def naturales(pelo_por_piel: dict) -> set[str]:
    """Every washed hair tone some skin can carry."""
    return {color for tabla in pelo_por_piel.values() for color, peso in tabla.items() if peso > 0}


def _pieles(tabla_piel: dict, pelo_por_piel: dict, piel: str | None, pelo: str | None) -> dict[str, int]:
    return {
        tono: peso
        for tono, peso in tabla_piel.items()
        if peso > 0
        and (piel is None or tono == piel)
        and (pelo is None or pelo_por_piel.get(tono, {}).get(pelo, 0) > 0)
    }


def validar_suelto(pelo_por_piel: dict, piel: str | None, pelo: str | None) -> None:
    """Pins for a faction without phenotype weights: hair still natural and fit for the skin."""
    if pelo is None:
        return
    if pelo not in naturales(pelo_por_piel):
        raise FenotipoImposible(f"pelo/{pelo}: no es un color natural (pelo lavado)")
    if piel is not None and pelo_por_piel.get(piel, {}).get(pelo, 0) <= 0:
        raise FenotipoImposible(f"pelo/{pelo} no cuadra con piel/{piel}")


def sortear(
    pick: Pick,
    pesos_faccion: dict[str, int],
    ascendencias: dict,
    pelo_por_piel: dict,
    fijos: dict[str, str],
) -> tuple[str, str, str]:
    """Draw (ancestry, skin, hair), honouring the pinned ones; raise if they cannot meet."""
    piel, pelo = fijos.get("piel"), fijos.get("pelo")
    validar_suelto(pelo_por_piel, piel, pelo)
    ascendencia = fijos.get("ascendencia")
    if ascendencia is not None:
        if ascendencia not in ascendencias:
            raise FenotipoImposible(f"ascendencia/{ascendencia}: no existe")
        pieles = _pieles(ascendencias[ascendencia]["piel"], pelo_por_piel, piel, pelo)
        if not pieles:
            raise FenotipoImposible(f"ascendencia/{ascendencia} no da esa piel y ese pelo")
    else:
        candidatas = {
            a: peso
            for a, peso in pesos_faccion.items()
            if peso > 0 and _pieles(ascendencias[a]["piel"], pelo_por_piel, piel, pelo)
        }
        if not candidatas:
            raise FenotipoImposible("ninguna ascendencia de la facción da esa piel y ese pelo")
        ascendencia = pick(candidatas)
        pieles = _pieles(ascendencias[ascendencia]["piel"], pelo_por_piel, piel, pelo)
    piel = pick(pieles)
    if pelo is None:
        pelo = pick({c: p for c, p in pelo_por_piel[piel].items() if p > 0})
    return ascendencia, piel, pelo
