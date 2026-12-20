"""Dress a generated sheet of a Cadena de Mando army with its uniform (syv-pj SSOT).

Sheets of the two game armies draw their uniform with `domain.uniforme` (the port of
the game's rules) under their own derived seed; the uniform replaces the drawn
`equipo/vestidura/*` garments and is stored as `uniforme/<paso>/<slug>` tags.

"""

from __future__ import annotations

from ..domain import uniforme
from ..domain.entities import Character
from ..domain.tags import dedupe_last_wins
from ..ports.catalog import CatalogProvider
from .rng import PortableRng

VESTIDURA = "equipo/vestidura/"


def army_of(catalog: CatalogProvider, tags: list[str]) -> dict | None:
    """The `cadena_de_mando` army entry whose faction the sheet carries, or None."""
    ejercitos = catalog.reglas()["cadena_de_mando"]["ejercitos"]
    owned = set(tags)
    return next((e for e in ejercitos if f"faccion/{e['faccion']}" in owned), None)


def dress(catalog: CatalogProvider, character: Character, seed: str) -> None:
    """Draw and tag the uniform of an army sheet in place; other sheets are left as is."""
    army = army_of(catalog, character.tags)
    if army is None:
        return
    reglas = catalog.uniforme()
    rules, profile = reglas["pasos"], reglas["ejercitos"].get(army["nombre"])
    sexo = catalog.reglas()["cadena_de_mando"]["sexo"].get(character.identity.gender, {}).get("sexo")
    post = uniforme.profile_post(character.tags, profile or {})
    decision = uniforme.decide(rules, profile, post, sexo, PortableRng(f"{seed}:uniforme"))
    uniforme.apply_vello(decision, profile, sexo, PortableRng(f"{seed}:vello"))
    kept = [t for t in character.tags if not t.startswith(VESTIDURA) and not uniforme.is_uniform_tag(t)]
    character.tags = dedupe_last_wins(kept + uniforme.to_tags(rules, decision))
