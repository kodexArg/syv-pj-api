"""Phase 1 (affiliation) — Planner + per-parameter resolvers.

Covers the catalog probability invariants (every table totals 100%) and the
resolver behaviour: faction draw/override, faction-scoped subfaction & rank
ladders, command tags, specialty pools (including flat factions with no
specialty), age constraints, and seed reproducibility.
"""

from __future__ import annotations

import pytest

import asyncio

from personajes.adapters.catalog.files import FileCatalog
from personajes.adapters.prose.stub import StubProseProvider
from personajes.domain.catalog import parents_of
from personajes.generation.pipeline import generate_character

CATALOG = FileCatalog()


def _gen(semilla, **parametros):
    return asyncio.run(
        generate_character(
            catalog=CATALOG,
            prose_provider=StubProseProvider(),
            parametros=parametros,
            semilla=semilla,
        )
    )[0]


def _tags_with(tags, prefix):
    return [t for t in tags if t == prefix or t.startswith(prefix + "/")]


# ── Catalog probability invariants: everything totals 100% ──────────────────────

@pytest.mark.xfail(strict=True, reason="syv-pj#16: catalog weights no longer sum 100 upstream")
def test_faccion_probabilities_total_100():
    assert sum(f["probabilidad"] for f in CATALOG.facciones()) == 100


def test_subfaccion_probabilities_total_100_per_parent():
    porfaccion: dict[str, int] = {}
    for s in CATALOG.subfacciones():
        for padre in parents_of(s):
            porfaccion[padre] = porfaccion.get(padre, 0) + s["probabilidad"]
    assert porfaccion  # there is at least one parent
    # A parent whose only subfactions are fixed (probability 0, e.g. ejercito_regular) has no draw table.
    assert all(total in (0, 100) for total in porfaccion.values())


@pytest.mark.xfail(strict=True, reason="syv-pj#16: catalog weights no longer sum 100 upstream")
def test_rango_ladders_total_100_per_faccion():
    porfaccion: dict[str, int] = {}
    for r in CATALOG.rangos():
        porfaccion[r["faccion"]] = porfaccion.get(r["faccion"], 0) + r["probabilidad"]
    assert len(porfaccion) == len(CATALOG.facciones())  # every faction has a ladder
    assert all(total == 100 for total in porfaccion.values())


@pytest.mark.xfail(strict=True, reason="syv-pj#16: catalog weights no longer sum 100 upstream")
def test_especialidad_pools_total_100():
    pools = CATALOG.especialidades()
    assert pools
    for pool in pools.values():
        assert sum(r["probabilidad"] for r in pool) == 100


# ── Resolver behaviour ──────────────────────────────────────────────────────────

def test_faccion_override_is_respected():
    char = _gen("s1", faccion="iglesia")
    assert "faccion/iglesia" in char.tags


def test_subfaccion_belongs_to_its_faccion():
    padres = {s["slug"]: parents_of(s) for s in CATALOG.subfacciones()}
    for i in range(40):
        char = _gen(f"sub-{i}", faccion="iglesia")
        sub = _tags_with(char.tags, "subfaccion")
        assert sub, "iglesia siempre tiene subfacción"
        slug = sub[0].split("/", 1)[1]
        assert "iglesia" in padres[slug]


def test_flat_faction_has_no_subfaccion_no_especialidad_no_mando():
    # refugiados_y_parias: a single flat rank, no internal branches, no specialty.
    for i in range(20):
        char = _gen(f"paria-{i}", faccion="refugiados_y_parias")
        assert "rango/paria" in char.tags
        assert _tags_with(char.tags, "subfaccion") == []
        assert _tags_with(char.tags, "especialidad") == []
        assert _tags_with(char.tags, "mando") == []


def test_commanding_rank_emits_mando_tag():
    char = _gen("cmd", faccion="fuerzas_armadas", rango="coronel")
    assert "mando/regimiento" in char.tags


def test_non_commanding_rank_has_no_mando():
    char = _gen("troop", faccion="fuerzas_armadas", rango="recluta")
    assert _tags_with(char.tags, "mando") == []


def test_age_respects_rank_range():
    # sargento: edad_min 26, edad_max 45.
    for i in range(30):
        char = _gen(f"edad-{i}", faccion="fuerzas_armadas", rango="sargento")
        assert 26 <= char.identity.age <= 45


def test_subfaction_pool_drives_especialidad():
    # The Inquisition pool has no `sin_especialidad`: a member always carries an inquisition specialty.
    inquisicion_slugs = {r["slug"] for r in CATALOG.especialidades()["inquisicion"]}
    for i in range(30):
        char = _gen(f"inq-{i}", faccion="iglesia", subfaccion="inquisicion")
        esps = _tags_with(char.tags, "especialidad")
        assert len(esps) == 1
        assert esps[0] in inquisicion_slugs


def test_phase1_is_reproducible_by_seed():
    a = _gen("rep", faccion="gremio_de_comercio")
    b = _gen("rep", faccion="gremio_de_comercio")
    axis = ("faccion", "subfaccion", "rango", "mando", "especialidad")
    for prefix in axis:
        assert _tags_with(a.tags, prefix) == _tags_with(b.tags, prefix)
