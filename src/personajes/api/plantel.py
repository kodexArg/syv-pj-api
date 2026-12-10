"""Cadena de Mando roster service — generates every squad post and exports it to Godot's schema.

Each post is generated with its army's faction, the squad's subfaccion, the post's rank
and (when set) its specialty pinned. Gender is drawn only among the genders the export
table knows, so `cuerpo.sexo` is always present. Head and torso come from the squad's
`vestidura` (the post's axis replaces the base axis).

"""

from __future__ import annotations

from ..domain.cadena_de_mando import character_seed, envelope, export_character
from ..generation.pipeline import generate_character
from ..generation.rng import PortableRng
from ..ports.catalog import CatalogProvider
from ..ports.prose import ProseProvider

REGLA = "cadena_de_mando"


class EjercitoDesconocido(Exception):
    """The requested army is not part of Cadena de Mando — surfaces as HTTP 404."""


def _posts(escuadra: dict) -> list[dict]:
    """Expand `cantidad` so each squad slot is one entry, numbered from 1."""
    posts: list[dict] = []
    for puesto in escuadra["puestos"]:
        for i in range(puesto.get("cantidad", 1)):
            posts.append({**puesto, "orden": puesto["orden"] + i})
    return posts


def _pick(rng: PortableRng, weights: dict | None) -> str | None:
    if not weights:
        return None
    return rng.weighted_choice(list(weights.items()), lambda kv: kv[1])[0]


def _vestidura(escuadra: dict, puesto: dict, rng: PortableRng, tabla_torso: dict) -> tuple[str | None, str | None]:
    base = escuadra.get("vestidura_base") or {}
    own = puesto.get("vestidura") or {}
    cabeza = _pick(rng, own.get("cabeza", base.get("cabeza")))
    fija = own.get("fija", base.get("fija", []))
    torso = next((slug for slug in fija if slug in tabla_torso), None)
    drawn = _pick(rng, own.get("torso", base.get("torso")))
    return cabeza, torso or drawn


async def build_plantel(
    *,
    catalog: CatalogProvider,
    prose: ProseProvider,
    semilla: int,
    ejercito: str | None = None,
) -> dict:
    reglas = catalog.reglas()
    tabla = reglas[REGLA]
    ejercitos = tabla["ejercitos"]
    if ejercito is not None:
        ejercitos = [e for e in ejercitos if e["nombre"] == ejercito]
        if not ejercitos:
            raise EjercitoDesconocido(ejercito)

    escuadras = {e["faccion"]: e for e in catalog.categoria("escuadra")}
    generos = {g: w for g, w in reglas["genero_pesos"].items() if g in tabla["sexo"]}

    plantel: list[dict] = []
    for army in ejercitos:
        escuadra = escuadras[army["faccion"]]
        for puesto in _posts(escuadra):
            numero = army["desde"] + puesto["orden"] - 1
            seed = character_seed(semilla, numero)
            genero = _pick(PortableRng(f"{seed}:sexo"), generos)
            parametros = {"genero": genero}
            if escuadra.get("subfaccion"):
                parametros["subfaccion"] = escuadra["subfaccion"]
            if puesto.get("especialidad"):
                parametros["especialidad"] = puesto["especialidad"]
            character, _ = await generate_character(
                catalog=catalog,
                prose_provider=prose,
                parametros=parametros,
                faccion=army["faccion"],
                rango=puesto["rango"],
                semilla=str(seed),
            )
            cabeza, torso = _vestidura(escuadra, puesto, PortableRng(f"{seed}:vestidura"), tabla["torso"])
            plantel.append(
                export_character(
                    tabla,
                    semilla=seed,
                    numero=numero,
                    ejercito=army["nombre"],
                    puesto=puesto["orden"],
                    nombre=puesto["nombre"],
                    genero=character.identity.gender,
                    tags=character.tags,
                    cabeza=cabeza,
                    torso=torso,
                )
            )
    return envelope(tabla, plantel)
