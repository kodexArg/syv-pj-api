"""The `filtro` (MODEL.md §4.1): one vocabulary for listing and for squad constraints.

`failure(character, filtro)` returns why a character does not meet a filter (Spanish,
it surfaces as the 409 `detail`), or None when it does.

"""

from __future__ import annotations

from .entities import Character
from .tags import category_of, slug_of

KEYS = (
    "faccion", "rango", "genero", "edad_min", "edad_max",
    "cuerpo_min", "cuerpo_max", "mente_min", "mente_max", "alma_min", "alma_max",
    "foto", "tags",
)
_ATTRS = ("cuerpo", "mente", "alma")


def _slugs(character: Character, category: str) -> set[str]:
    return {slug_of(t) for t in character.tags if category_of(t) == category}


def failure(character: Character, filtro: dict) -> str | None:
    if not filtro:
        return None
    unknown = set(filtro) - set(KEYS)
    if unknown:
        return f"filtro con claves desconocidas: {sorted(unknown)}"
    if filtro.get("faccion") and filtro["faccion"] not in _slugs(character, "faccion"):
        return f"no es de la facción {filtro['faccion']}"
    if filtro.get("rango") and filtro["rango"] not in _slugs(character, "rango"):
        return f"no tiene el rango {filtro['rango']}"
    if filtro.get("genero") and character.identity.gender != filtro["genero"]:
        return f"no es de género {filtro['genero']}"
    if filtro.get("edad_min") is not None and character.identity.age < filtro["edad_min"]:
        return f"tiene menos de {filtro['edad_min']} años"
    if filtro.get("edad_max") is not None and character.identity.age > filtro["edad_max"]:
        return f"tiene más de {filtro['edad_max']} años"
    for attr in _ATTRS:
        value = getattr(character.attributes, attr)
        low, high = filtro.get(f"{attr}_min"), filtro.get(f"{attr}_max")
        if low is not None and value < low:
            return f"{attr} menor que {low}"
        if high is not None and value > high:
            return f"{attr} mayor que {high}"
    if filtro.get("foto") is not None and bool(character.portrait) != bool(filtro["foto"]):
        return "con foto" if character.portrait else "sin foto"
    owned = set(character.tags)
    for tag in filtro.get("tags") or []:
        if tag not in owned:
            return f"no porta el tag {tag}"
    return None


def merge(*filtros: dict) -> dict:
    """Combine filters (AND): later scalars win, tags accumulate."""
    out: dict = {}
    tags: list[str] = []
    for f in filtros:
        for key, value in (f or {}).items():
            if key == "tags":
                tags.extend(value or [])
            elif value is not None:
                out[key] = value
    if tags:
        out["tags"] = list(dict.fromkeys(tags))
    return out
