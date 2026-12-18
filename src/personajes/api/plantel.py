"""Cadena de Mando roster service — one sheet per squad post, exported to Godot's schema.

Each post is generated with its army's faction, the squad's subfaccion, the post's rank
and (when set) its specialty pinned. Gender is drawn only among the genders the export
table knows, so `cuerpo.sexo` is always present. The squad's `vestidura` (the post's
axis replaces the base axis) replaces the drawn garments as `equipo/vestidura/*` tags,
and the sheet carries its slot as `cadena_de_mando/<numero>`.

The Godot export reads only the sheet, so a generated roster and a canonized one
export the same way (API.md §2.1).

"""

from __future__ import annotations

import hashlib

from ..domain.cadena_de_mando import (
    PLACE,
    VESTIDURA,
    character_seed,
    envelope,
    export_character,
    numero_of,
    place_tag,
)
from ..domain.entities import Character
from ..domain.tags import dedupe_last_wins
from ..generation.pipeline import generate_character
from ..generation.rng import PortableRng
from ..ports.catalog import CatalogProvider
from ..ports.prose import ProseProvider
from ..ports.storage import CharacterRepository
from .serializers import personaje_to_contract

REGLA = "cadena_de_mando"
FORMATOS = ("barraca", "hoja")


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


def _vestidura(escuadra: dict, puesto: dict, rng: PortableRng) -> list[str]:
    """The squad garments for one post, as catalog slugs (fixed first, then head, torso, neck)."""
    base = escuadra.get("vestidura_base") or {}
    own = puesto.get("vestidura") or {}
    garments = list(own.get("fija", base.get("fija", [])))
    for eje in ("cabeza", "torso", "cuello"):
        slug = _pick(rng, own.get(eje, base.get(eje)))
        if slug and slug != "nada":
            garments.append(slug)
    return garments


class _Roster:
    """The `cadena_de_mando` table plus its squads, indexed by roster number."""

    def __init__(self, catalog: CatalogProvider, ejercito: str | None) -> None:
        self.reglas = catalog.reglas()
        self.tabla = self.reglas[REGLA]
        ejercitos = self.tabla["ejercitos"]
        if ejercito is not None:
            ejercitos = [e for e in ejercitos if e["nombre"] == ejercito]
            if not ejercitos:
                raise EjercitoDesconocido(ejercito)
        escuadras = {e["faccion"]: e for e in catalog.categoria("escuadra")}
        # numero -> (army, squad, post)
        self.slots: dict[int, tuple[dict, dict, dict]] = {}
        for army in ejercitos:
            escuadra = escuadras[army["faccion"]]
            for puesto in _posts(escuadra):
                self.slots[army["desde"] + puesto["orden"] - 1] = (army, escuadra, puesto)

    def export(self, character: Character, numero: int) -> dict:
        army, _, puesto = self.slots[numero]
        return export_character(
            self.tabla,
            semilla=_sheet_seed(character),
            numero=numero,
            ejercito=army["nombre"],
            puesto=puesto["orden"],
            nombre=puesto["nombre"],
            genero=character.identity.gender,
            tags=character.tags,
            slug=character.identity.slug,
        )

    def render(self, characters: dict[int, Character], formato: str) -> dict:
        ordered = sorted(characters.items())
        if formato == "hoja":
            return envelope(self.tabla, [personaje_to_contract(c) for _, c in ordered], contrato="hoja")
        return envelope(self.tabla, [self.export(c, n) for n, c in ordered])


def _sheet_seed(character: Character) -> int:
    """The integer seed Godot uses to fill untranslated fields."""
    semilla = str((character.extras or {}).get("semilla", ""))
    if semilla.isdigit():
        return int(semilla)
    key = semilla or character.identity.slug or character.identity.name
    return int(hashlib.sha256(key.encode()).hexdigest()[:8], 16) & 0x7FFFFFFF


async def _post_sheet(
    roster: _Roster, catalog: CatalogProvider, prose: ProseProvider, semilla: int, numero: int
) -> Character:
    army, escuadra, puesto = roster.slots[numero]
    seed = character_seed(semilla, numero)
    generos = {g: w for g, w in roster.reglas["genero_pesos"].items() if g in roster.tabla["sexo"]}
    parametros = {"genero": _pick(PortableRng(f"{seed}:sexo"), generos)}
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
    garments = _vestidura(escuadra, puesto, PortableRng(f"{seed}:vestidura"))
    kept = [t for t in character.tags if not t.startswith(VESTIDURA) and not t.startswith(PLACE + "/")]
    character.tags = dedupe_last_wins(kept + [VESTIDURA + g for g in garments] + [place_tag(numero)])
    character.extras = {**(character.extras or {}), "semilla": str(seed)}
    return character


async def build_plantel(
    *,
    catalog: CatalogProvider,
    prose: ProseProvider,
    semilla: int,
    ejercito: str | None = None,
    formato: str = "barraca",
) -> dict:
    """Generate every post of one army (16) or both (32)."""
    roster = _Roster(catalog, ejercito)
    sheets = {n: await _post_sheet(roster, catalog, prose, semilla, n) for n in roster.slots}
    return roster.render(sheets, formato)


async def build_plantel_canonizado(
    *,
    catalog: CatalogProvider,
    repo: CharacterRepository,
    ejercito: str | None = None,
    formato: str = "barraca",
) -> dict:
    """The canonized roster: one holder per post, the latest `canonizado_en` wins."""
    roster = _Roster(catalog, ejercito)
    holders: dict[int, Character] = {}
    for character in await repo.tagged(PLACE):
        numero = numero_of(character.tags)
        if numero not in roster.slots:
            continue
        current = holders.get(numero)
        if current is None or _rank(character) > _rank(current):
            holders[numero] = character
    return roster.render(holders, formato)


def _rank(character: Character) -> tuple[str, str]:
    return (character.metadata.canonizado_en or "", character.identity.slug or "")
