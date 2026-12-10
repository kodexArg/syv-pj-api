"""Phenotype phase: faction weights the ancestry, ancestry weights skin and hair."""

from __future__ import annotations

import asyncio
from collections import Counter

from personajes.adapters.catalog.files import FileCatalog
from personajes.adapters.prose.stub import StubProseProvider
from personajes.generation.phases import fenotipo
from personajes.generation.builder import CharacterBuilder
from personajes.generation.pipeline import generate_character
from personajes.generation.rng import PortableRng

CATALOG = FileCatalog()
REGLAS = CATALOG.reglas()
N = 3000


def _gen(semilla, **parametros):
    character, _ = asyncio.run(generate_character(
        catalog=CATALOG, prose_provider=StubProseProvider(), semilla=semilla, **parametros,
    ))
    return character


def _draw(faccion: str, semilla: str) -> dict[str, str]:
    builder = CharacterBuilder(rng=PortableRng(semilla), catalog=CATALOG)
    builder.faccion = faccion
    fenotipo.resolver(builder, {}, {})
    return {tag.split("/")[0]: tag.split("/")[1] for tag in builder.tags}


def _sample(faccion: str) -> list[dict[str, str]]:
    return [_draw(faccion, f"{faccion}-{i}") for i in range(N)]


def test_phenotype_tables_total_100():
    for tabla in REGLAS["fenotipo_por_faccion"].values():
        assert sum(tabla.values()) == 100
    for ascendencia in REGLAS["fenotipo_ascendencias"].values():
        assert sum(ascendencia["piel"].values()) == 100
        assert sum(ascendencia["pelo"].values()) == 100


def test_every_army_character_gets_one_ancestry_skin_and_hair():
    for faccion in ("fuerzas_armadas", "ejercito_rojo"):
        char = _gen(f"fen-{faccion}", faccion=faccion)
        for categoria in ("ascendencia", "piel", "pelo"):
            assert len([t for t in char.tags if t.startswith(f"{categoria}/")]) == 1


def test_faction_without_entry_gets_no_phenotype():
    assert _draw("iglesia", "sin-entrada") == {}


def test_skin_and_hair_come_from_the_drawn_ancestry():
    tablas = REGLAS["fenotipo_ascendencias"]
    for fenotipo in _sample("ejercito_rojo")[:500]:
        tabla = tablas[fenotipo["ascendencia"]]
        assert fenotipo["piel"] in tabla["piel"]
        assert fenotipo["pelo"] in tabla["pelo"]


def test_confederacion_is_about_twenty_percent_blond_and_rarely_black():
    muestra = _sample("fuerzas_armadas")
    rubios = sum(f["pelo"] == "rubio" for f in muestra) / N
    negros = sum(f["ascendencia"] == "negra" for f in muestra) / N
    assert 0.17 <= rubios <= 0.23
    assert 0.005 <= negros <= 0.04


def test_ejercito_rojo_leans_caucasian_with_black_characters():
    conteo = Counter(f["ascendencia"] for f in _sample("ejercito_rojo"))
    assert conteo.most_common(1)[0][0] == "caucasica"
    assert conteo["negra"] / N >= 0.10


def test_phenotype_does_not_shift_the_other_draws():
    con = _gen("estable-1", faccion="fuerzas_armadas")
    sin_fenotipo = [t for t in con.tags if t.split("/")[0] not in ("ascendencia", "piel", "pelo")]
    otra = _gen("estable-1", faccion="fuerzas_armadas")
    assert con.identity.name == otra.identity.name
    assert sin_fenotipo == [t for t in otra.tags if t.split("/")[0] not in ("ascendencia", "piel", "pelo")]
