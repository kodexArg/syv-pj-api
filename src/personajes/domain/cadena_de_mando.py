"""Export of a character to the Cadena de Mando (Godot) schema — pure translation.

The translation table is the `cadena_de_mando` rule from the `syv-pj` catalog. A tag
with no entry in the table is left out: the Godot client fills that field from `semilla`.

"""

from __future__ import annotations

import hashlib
import json

from . import uniforme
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


def _canon(obj: object) -> bytes:
    """API.md «Huella»: UTF-8 JSON, sorted keys, no spaces, non-ASCII kept."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def huella(reglas: str, personaje: dict) -> str:
    """Fingerprint of one served roster entry (without its own `huella`)."""
    return hashlib.sha256(_canon({"reglas": reglas, "personaje": personaje})).hexdigest()


def envelope(tabla: dict, personajes: list[dict], contrato: str | None = None, reglas: str = "") -> dict:
    """Wrap characters in the roster envelope (`barraca_syv_pj` unless told otherwise), fingerprinted."""
    stamped = [{**p, "huella": huella(reglas, p)} for p in personajes]
    total = hashlib.sha256(_canon({"reglas": reglas, "huellas": [p["huella"] for p in stamped]})).hexdigest()
    return {"version": tabla["version"], "contrato": contrato or tabla["contrato"], "huella": total, "personajes": stamped}


PLACE = "cadena_de_mando"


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


def hair_colors(reglas_uniforme: dict) -> dict[str, int]:
    """`pelo` tag slug -> Godot hair color index, from `pelo_colores` (the SSOT palette)."""
    return {c["slug"]: c["indice"] for c in reglas_uniforme["pelo_colores"]}


def aspect(tabla: dict, reglas_uniforme: dict, tags: list[str], genero: str) -> dict | None:
    """What Cadena de Mando draws for a sheet, in Godot values; None outside the game armies.

    Flat: `sexo`, `plantilla`, `piel`, `color_pelo`, `peinado`, every uniform step, `mano`.
    A value the sheet does not carry is left out.
    """
    owned = set(tags)
    if not any(f"faccion/{e['faccion']}" in owned for e in tabla["ejercitos"]):
        return None
    sexo = tabla["sexo"].get(genero, {})
    weapons = [t.split("/")[-1] for t in tags if t.startswith("equipo/arma/")]
    return _compact(
        {
            "sexo": sexo.get("sexo"),
            "plantilla": sexo.get("plantilla"),
            "piel": _first_mapped(tags, "piel", tabla["piel_tono"]),
            "color_pelo": _first_mapped(tags, "pelo", hair_colors(reglas_uniforme)),
            **uniforme.from_tags(reglas_uniforme, tags),
            "mano": next((tabla["mano"][w] for w in weapons if w in tabla["mano"]), None),
        }
    )


def export_character(
    tabla: dict,
    reglas_uniforme: dict,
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
    """Build one Godot-schema character from its sheet's tags (the `barraca_syv_pj` shape of `aspect`)."""
    sexo = tabla["sexo"].get(genero, {})
    weapons = [t.split("/")[-1] for t in tags if t.startswith("equipo/arma/")]
    decision = uniforme.from_tags(reglas_uniforme, tags)
    # Steps the rules table moves from `uniforme` to `pelo` (hairstyle, beard, moustache).
    hair = {name: decision.pop(name) for name in tabla.get("pelo", {}).get("pasos", ["peinado"]) if name in decision}
    mano = next((tabla["mano"][w] for w in weapons if w in tabla["mano"]), None)
    return {
        "semilla": semilla,
        "identidad": {"numero": numero, "ejercito": ejercito, "puesto": puesto, "nombre": nombre, "slug": slug},
        "cuerpo": _compact({"sexo": sexo.get("sexo"), "plantilla": sexo.get("plantilla")}),
        "piel": _compact({"tono": _first_mapped(tags, "piel", tabla["piel_tono"])}),
        "rostro": tabla["rostro"],
        "pelo": _compact({"color": _first_mapped(tags, "pelo", hair_colors(reglas_uniforme)), **hair}),
        "uniforme": _compact({**decision, "mano": mano}),
    }
