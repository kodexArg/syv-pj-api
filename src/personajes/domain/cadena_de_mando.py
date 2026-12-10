"""Export of a character to the Cadena de Mando (Godot) schema — pure translation.

The translation table is the `cadena_de_mando` rule from the `syv-pj` catalog. A tag
with no entry in the table is left out: the Godot client fills that field from `semilla`.

"""

from __future__ import annotations

import hashlib

from .tags import category_of, slug_of


def character_seed(semilla: int, numero: int) -> int:
    """Derive a stable 31-bit seed for roster slot `numero` from the roster seed."""
    digest = hashlib.sha256(f"{semilla}:{numero}".encode()).hexdigest()
    return int(digest[:8], 16) & 0x7FFFFFFF


def _first_mapped(tags: list[str], categoria: str, tabla: dict) -> object | None:
    for tag in tags:
        if category_of(tag) == categoria and slug_of(tag) in tabla:
            return tabla[slug_of(tag)]
    return None


def _compact(d: dict) -> dict:
    return {k: v for k, v in d.items() if v is not None}


def envelope(tabla: dict, personajes: list[dict]) -> dict:
    """Wrap exported characters in the `barraca_syv_pj` contract envelope."""
    return {"version": tabla["version"], "contrato": tabla["contrato"], "personajes": personajes}


def export_character(
    tabla: dict,
    *,
    semilla: int,
    numero: int,
    ejercito: str,
    puesto: int,
    nombre: str,
    genero: str,
    tags: list[str],
    cabeza: str | None = None,
    torso: str | None = None,
    slug: str | None = None,
) -> dict:
    """Build one Godot-schema character. `cabeza`/`torso` are catalog slugs."""
    sexo = tabla["sexo"].get(genero, {})
    rango = next((slug_of(t) for t in tags if category_of(t) == "rango"), None)
    weapons = [t.split("/")[-1] for t in tags if t.startswith("equipo/arma/")]
    return {
        "semilla": semilla,
        "identidad": {"numero": numero, "ejercito": ejercito, "puesto": puesto, "nombre": nombre, "slug": slug},
        "cuerpo": _compact({"sexo": sexo.get("sexo"), "plantilla": sexo.get("plantilla")}),
        "piel": _compact({"tono": _first_mapped(tags, "piel", tabla["piel_tono"])}),
        "rostro": tabla["rostro"],
        "pelo": _compact({"color": _first_mapped(tags, "pelo", tabla["pelo_color"])}),
        "uniforme": _compact(
            {
                "cabeza": tabla["cabeza"].get(cabeza) if cabeza else None,
                "torso": tabla["torso"].get(torso) if torso else None,
                "hombros": tabla["hombros"].get(rango) if rango else None,
                "mano": next((tabla["mano"][w] for w in weapons if w in tabla["mano"]), None),
            }
        ),
    }
