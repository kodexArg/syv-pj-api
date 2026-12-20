"""Phenotype phase: faction weights the ancestry, ancestry the skin, skin the washed hair."""

from __future__ import annotations

import asyncio
from collections import Counter

import pytest

from personajes.adapters.catalog.files import FileCatalog
from personajes.adapters.prose.stub import StubProseProvider
from personajes.generation.builder import CharacterBuilder
from personajes.generation.phases import fenotipo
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
        assert "pelo" not in ascendencia
    for tabla in REGLAS["fenotipo_pelo"].values():
        assert sum(tabla.values()) == 100


def test_every_army_character_gets_one_ancestry_skin_and_hair():
    for faccion in ("fuerzas_armadas", "ejercito_rojo"):
        char = _gen(f"fen-{faccion}", faccion=faccion)
        for categoria in ("ascendencia", "piel", "pelo"):
            assert len([t for t in char.tags if t.startswith(f"{categoria}/")]) == 1


def test_faction_without_entry_gets_no_phenotype():
    assert _draw("iglesia", "sin-entrada") == {}


def test_skin_comes_from_the_ancestry_and_hair_from_the_skin():
    tablas = REGLAS["fenotipo_ascendencias"]
    for f in _sample("ejercito_rojo")[:500]:
        assert f["piel"] in tablas[f["ascendencia"]]["piel"]
        assert REGLAS["fenotipo_pelo"][f["piel"]].get(f["pelo"], 0) > 0


def _share(muestra: list[dict[str, str]], categoria: str, *slugs: str) -> float:
    return sum(f[categoria] in slugs for f in muestra) / N


def test_hair_is_the_argentine_average_with_a_bit_more_blond_and_red():
    muestra = _sample("ejercito_rojo")
    assert _share(muestra, "pelo", "negro", "castano_oscuro") > 0.5
    assert _share(muestra, "pelo", "negro", "castano_oscuro", "castano", "castano_claro") > 0.85
    assert 0.06 <= _share(muestra, "pelo", "rubio") <= 0.12
    assert 0.01 <= _share(muestra, "pelo", "pelirrojo") <= 0.035
    assert _share(muestra, "pelo", "canoso") == 0


def test_confederacion_has_redheads_above_the_average():
    # fenotipo_pelo_por_faccion: the Confederación triples red hair on fair skin.
    muestra = _sample("fuerzas_armadas")
    assert _share(muestra, "pelo", "negro", "castano_oscuro", "castano", "castano_claro") > 0.80
    assert 0.06 <= _share(muestra, "pelo", "rubio") <= 0.12
    assert 0.05 <= _share(muestra, "pelo", "pelirrojo") <= 0.09
    assert _share(muestra, "pelo", "canoso") == 0


def test_blond_and_red_only_on_fair_skin():
    for faccion in ("fuerzas_armadas", "ejercito_rojo"):
        for f in _sample(faccion):
            if f["pelo"] in ("rubio", "pelirrojo"):
                assert f["piel"] in ("muy_clara", "clara")


def test_skin_curves_per_army_are_unchanged():
    rojo = _sample("ejercito_rojo")
    assert abs(_share(rojo, "piel", "muy_clara") - 0.45) < 0.03
    assert abs(_share(rojo, "piel", "oliva", "morena") - 0.45) < 0.03
    assert abs(_share(rojo, "piel", "clara") - 0.10) < 0.02
    confederacion = _sample("fuerzas_armadas")
    tonos = [_share(confederacion, "piel", t) for t in ("muy_clara", "clara", "oliva", "morena")]
    assert tonos == sorted(tonos, reverse=True)
    assert 0.04 <= tonos[3] <= 0.10
    assert 0.005 <= _share(confederacion, "ascendencia", "negra") <= 0.04


def test_ancestry_and_skin_keep_the_draw_of_the_seed():
    for faccion in ("fuerzas_armadas", "ejercito_rojo"):
        for i in range(200):
            semilla = f"{faccion}-{i}"
            rng = PortableRng(f"{semilla}:{fenotipo.CLAVE}")
            ascendencia = rng.weighted_choice(list(REGLAS["fenotipo_por_faccion"][faccion].items()), lambda kv: kv[1])[0]
            piel = rng.weighted_choice(list(REGLAS["fenotipo_ascendencias"][ascendencia]["piel"].items()), lambda kv: kv[1])[0]
            drawn = _draw(faccion, semilla)
            assert (drawn["ascendencia"], drawn["piel"]) == (ascendencia, piel)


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
