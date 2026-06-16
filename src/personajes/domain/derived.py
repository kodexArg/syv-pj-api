"""Derived fields — computed when serving, never persisted (MODEL.md §1, hoja §3.1).

Single source for `es_canon`, `fatiga_max`, `moral_max`, `fza_aportada`,
`filiacion`. Recomputed on every read so they cannot drift from the sheet.

Vault: #syv/pj/model #syv/pj/atributos · [[MODEL]] [[atributos]] [[hoja-personaje]]
"""

from __future__ import annotations

from .entities import Character
from .tags import slug_of, with_category, with_prefix


def es_canon(character: Character) -> bool:
    """A character is canonical once `canonizado_en` is set."""
    return character.metadata.canonizado_en is not None


def fatiga_max(character: Character) -> int:
    """MODEL.md §1: `fatiga_max = cuerpo + alma`."""
    return character.attributes.cuerpo + character.attributes.alma


def moral_max(character: Character) -> int:
    """MODEL.md §1: `moral_max = alma`."""
    return character.attributes.alma


def fza_aportada(character: Character) -> int:
    """From `especialidad/combate/*` tags: heroe -> 3, lider -> 2, default -> 1 (MODEL.md §1)."""
    combat_roles = {slug_of(t) for t in with_prefix(character.tags, "especialidad/combate")}
    if "heroe" in combat_roles:
        return 3
    if "lider" in combat_roles:
        return 2
    return 1


def filiacion(character: Character) -> dict | None:
    """From `faccion/*` + `rango/*` tags. Null if either is missing (hoja §3.1)."""
    factions = with_category(character.tags, "faccion")
    ranks = with_category(character.tags, "rango")
    if not factions or not ranks:
        return None
    return {"faccion": slug_of(factions[-1]), "rango": slug_of(ranks[-1])}


def compute_all(character: Character) -> dict:
    """The full derived block injected into every `personaje` response."""
    return {
        "es_canon": es_canon(character),
        "fatiga_max": fatiga_max(character),
        "moral_max": moral_max(character),
        "fza_aportada": fza_aportada(character),
        "filiacion": filiacion(character),
    }
