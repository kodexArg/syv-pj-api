"""Map the domain `Character` to the Spanish contract dict, and prune by `campos`.

Keeps the English-domain ↔ Spanish-contract mapping in one place (ADR-004).

"""

from __future__ import annotations

from ..domain.cadena_de_mando import aspect
from ..domain.derived import compute_all
from ..domain.entities import Appearance, Character, Milestone


def _hito_to_contract(hito: Milestone) -> dict:
    return {
        "fecha": hito.fecha,
        "tipo": hito.tipo,
        "descripcion": hito.descripcion,
        "actores": list(hito.actores),
        "encuentro": hito.encuentro,
        "metadata": dict(hito.metadata),
    }


def _apariencia_to_contract(appearance: Appearance | None) -> dict | None:
    if appearance is None:
        return None
    return {"rostro": appearance.face, "figura": appearance.figure, "presencia": appearance.presence}


def personaje_to_contract(character: Character, catalog=None) -> dict:
    """Full `personaje` payload: persisted blocks + derived fields.

    `aspecto` needs the catalog (export table + uniform rules); without it, it is None.
    """
    return {
        "identidad": {
            "slug": character.identity.slug,
            "nombre": character.identity.name,
            "sobrenombre": character.identity.nickname,
            "rol": character.identity.role,
            "especialidad": character.identity.specialty,
            "genero": character.identity.gender,
            "edad": character.identity.age,
        },
        "atributos": {
            "cuerpo": character.attributes.cuerpo,
            "mente": character.attributes.mente,
            "alma": character.attributes.alma,
        },
        "apariencia": _apariencia_to_contract(character.appearance),
        "tags": list(character.tags),
        "historia": character.story,
        "historial": [_hito_to_contract(h) for h in character.history],
        "metadatos": {
            "creado_en": character.metadata.creado_en,
            "canonizado_en": character.metadata.canonizado_en,
            "ultima_actualizacion": character.metadata.ultima_actualizacion,
        },
        "retrato": character.portrait,
        "extras": character.extras,
        **compute_all(character),
        "aspecto": _aspecto(character, catalog),
    }


def _aspecto(character: Character, catalog) -> dict | None:
    if catalog is None:
        return None
    return aspect(
        catalog.reglas()["cadena_de_mando"], catalog.uniforme()["pasos"], character.tags, character.identity.gender
    )


def prune_fields(payload: dict, campos: list[str]) -> dict:
    """Keep only the given dot-paths (API.md `campos=identidad.slug,atributos.cuerpo`)."""
    pruned: dict = {}
    for path in campos:
        parts = [p for p in path.split(".") if p]
        if not parts:
            continue
        src = payload
        dst = pruned
        ok = True
        for key in parts[:-1]:
            if not isinstance(src, dict) or key not in src:
                ok = False
                break
            src = src[key]
            dst = dst.setdefault(key, {})
        leaf = parts[-1]
        if ok and isinstance(src, dict) and leaf in src:
            dst[leaf] = src[leaf]
    return pruned
