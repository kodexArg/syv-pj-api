"""`GET /personajes` (API.md §1): filters, facets and paging over canonical characters.

Filtering runs in the service over `CharacterRepository.all()` (ADR-010); the facet
counts cover the whole filtered set, before paging.

"""

from __future__ import annotations

import unicodedata
from collections import Counter

from ..domain import filtro, uniforme
from ..domain.entities import Character
from ..domain.tags import category_of, slug_of
from ..ports.catalog import CatalogProvider

FACETS = ("ejercito", "puesto", "rango", "piel", "pelo", "cabeza", "torso", "pantalon", "escuadra")
UNIFORM_ALIASES = ("cabeza", "torso", "pantalon")
FREE = "libre"


class BadCursor(Exception):
    """422."""


def _fold(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


class Lister:
    def __init__(self, catalog: CatalogProvider, assigned: dict[str, str]) -> None:
        self.catalog = catalog
        self.assigned = assigned  # character slug -> squad slug
        self.armies = catalog.reglas()["cadena_de_mando"]["ejercitos"]
        reglas = catalog.uniforme()
        self.rules = reglas["pasos"]
        self.profiles = reglas["ejercitos"]

    def alias_tags(self, piel=None, pelo=None, **uniform) -> list[str]:
        tags = []
        if piel:
            tags.append(f"piel/{piel}")
        if pelo:
            tags.append(f"pelo/{pelo}")
        for paso in UNIFORM_ALIASES:
            if uniform.get(paso):
                tags.append(f"uniforme/{paso}/{uniforme.slugify(uniform[paso])}")
        return tags

    def army_of(self, character: Character) -> dict | None:
        owned = set(character.tags)
        return next((a for a in self.armies if f"faccion/{a['faccion']}" in owned), None)

    def facets_of(self, character: Character) -> dict:
        army = self.army_of(character)
        decision = uniforme.from_tags(self.rules, character.tags)
        by_cat = {}
        for tag in character.tags:
            by_cat.setdefault(category_of(tag), slug_of(tag))
        return {
            "ejercito": army["slug"] if army else None,
            "puesto": uniforme.profile_post(character.tags, self.profiles[army["nombre"]]) if army else None,
            "rango": by_cat.get("rango"),
            "piel": by_cat.get("piel"),
            "pelo": by_cat.get("pelo"),
            "cabeza": decision.get("cabeza"),
            "torso": decision.get("torso"),
            "pantalon": decision.get("pantalon"),
            "escuadra": self.assigned.get(character.identity.slug, FREE),
        }

    def matches(self, character: Character, criteria: dict, *, asignado, escuadra, puesto, q) -> bool:
        if filtro.failure(character, criteria) is not None:
            return False
        slug = character.identity.slug
        if asignado is not None and (slug in self.assigned) != asignado:
            return False
        if escuadra and self.assigned.get(slug) != escuadra:
            return False
        if puesto and self.facets_of(character)["puesto"] != puesto:
            return False
        if q:
            haystack = " ".join(filter(None, [character.identity.name, character.identity.nickname, slug]))
            if _fold(q) not in _fold(haystack):
                return False
        return True

    def page(self, characters: list[Character], *, pagina: int, por_pagina: int, cursor: str | None) -> dict:
        characters = sorted(
            characters, key=lambda c: (c.metadata.canonizado_en or "", c.identity.slug or ""), reverse=True
        )
        if cursor is not None:
            if not cursor.isdigit():
                raise BadCursor(cursor)
            start = int(cursor)
            pagina = start // por_pagina + 1
        else:
            start = (pagina - 1) * por_pagina
        end = start + por_pagina
        facetas: dict[str, Counter] = {f: Counter() for f in FACETS}
        for character in characters:
            for field, value in self.facets_of(character).items():
                if value is not None:
                    facetas[field][value] += 1
        return {
            "total": len(characters),
            "pagina": pagina,
            "por_pagina": por_pagina,
            "cursor_siguiente": str(end) if end < len(characters) else None,
            "personajes": characters[start:end],
            "facetas": {f: dict(c.most_common()) for f, c in facetas.items()},
        }
