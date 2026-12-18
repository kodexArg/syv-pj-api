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


def envelope(tabla: dict, personajes: list[dict], contrato: str | None = None) -> dict:
    """Wrap characters in the roster envelope (`barraca_syv_pj` unless told otherwise)."""
    return {"version": tabla["version"], "contrato": contrato or tabla["contrato"], "personajes": personajes}


PLACE = "cadena_de_mando"
VESTIDURA = "equipo/vestidura/"


def place_tag(numero: int) -> str:
    """The tag that seats a character on roster slot `numero`."""
    return f"{PLACE}/{numero}"


def numero_of(tags: list[str]) -> int | None:
    """The roster slot a character carries (last tag wins), or None."""
    numero = None
    for tag in tags:
        if category_of(tag) == PLACE and slug_of(tag).isdigit():
            numero = int(slug_of(tag))
    return numero


def _garment(tags: list[str], tabla: dict) -> object | None:
    for tag in tags:
        if tag.startswith(VESTIDURA) and slug_of(tag) in tabla:
            return tabla[slug_of(tag)]
    return None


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
    slug: str | None = None,
) -> dict:
    """Build one Godot-schema character from its sheet's tags.

    Head and torso come from the `equipo/vestidura/*` tags; no head garment in the
    table reads as `nada`.
    """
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
                "cabeza": _garment(tags, tabla["cabeza"]) or tabla["cabeza"].get("nada"),
                "torso": _garment(tags, tabla["torso"]),
                "hombros": tabla["hombros"].get(rango) if rango else None,
                "mano": next((tabla["mano"][w] for w in weapons if w in tabla["mano"]), None),
            }
        ),
    }
