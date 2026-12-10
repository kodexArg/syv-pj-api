"""Helpers over raw catalog entries (plain dicts read from syv-pj resources)."""

from __future__ import annotations


def parents_of(subfaccion: dict) -> list[str]:
    """A subfaction serves one faction or, when shared, a list of them."""
    padre = subfaccion.get("faccion_padre")
    if padre is None:
        return []
    return list(padre) if isinstance(padre, list) else [padre]
