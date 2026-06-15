"""Phases 3-7 (attributes · training · aspects · bonds · equipment) — Planner +
per-parameter resolvers.

Covers each migrated parameter surfacing where the contract expects it
(non-baseline attributes for a ranked faction; entrenamiento./habilidad./aspecto.
/lealtad./equipo.arma. tag prefixes; estado.disponible always present) plus seed
reproducibility of the full tag set — the migration must be behaviour-preserving.
"""

from __future__ import annotations

import asyncio

from kdx_pj_api.adapters.catalog.files import FileCatalog
from kdx_pj_api.adapters.prose.stub import StubProseProvider
from kdx_pj_api.generation.pipeline import generate_character

CATALOG = FileCatalog()

_BASELINE = (2, 2, 2)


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
    return [t for t in tags if t == prefix or t.startswith(prefix + ".")]


# ── Phase 3 — attributes ────────────────────────────────────────────────────────

def test_ranked_faction_gets_non_baseline_attributes():
    # sargento's rank table is not the ciudadano baseline {2,2,2}.
    char = _gen("attr", faccion="fuerzas_armadas", rango="sargento")
    triple = (char.attributes.fis, char.attributes.tac, char.attributes.men)
    assert triple != _BASELINE


def test_attributes_override_from_parameter():
    char = _gen("attr-ovr", faccion="iglesia", rango="canonigo", atributos={"fis": 9, "tac": 9, "men": 9})
    assert (char.attributes.fis, char.attributes.tac, char.attributes.men) == (9, 9, 9)


# ── Phase 4 — training: entrenamiento.* and habilidad.* ──────────────────────────

def test_recruit_always_gets_base_training():
    # recluta is keyed in entrenamiento_base_por_rango → deterministic base.
    for i in range(10):
        char = _gen(f"rec-{i}", faccion="fuerzas_armadas", rango="recluta")
        assert _tags_with(char.tags, "entrenamiento")


def test_role_skill_surfaces_as_habilidad():
    # habilidad_por_rol maps a few operative roles to a skill; survey until one rolls.
    seen = False
    for i in range(60):
        char = _gen(f"fa-{i}", faccion="fuerzas_armadas")
        if _tags_with(char.tags, "habilidad"):
            seen = True
            break
    assert seen, "some operative role implies a habilidad tag"


# ── Phase 5 — aspects: aspecto.* / rasgo.* / estado.disponible ───────────────────

def test_aspecto_surfaces_within_quota():
    seen = False
    for i in range(30):
        char = _gen(f"asp-{i}", faccion="iglesia", subfaccion="inquisicion")
        if _tags_with(char.tags, "aspecto"):
            seen = True
            break
    assert seen, "the aspect quota draws at least one aspecto across a batch"


def test_estado_disponible_is_always_present():
    for i in range(20):
        char = _gen(f"est-{i}", faccion="fuerzas_armadas")
        assert "estado.disponible" in char.tags


# ── Phase 6 — bonds: lealtad.* ───────────────────────────────────────────────────

def test_lealtad_tracks_the_faction():
    char = _gen("loy", faccion="fuerzas_armadas")
    assert "lealtad.fuerzas_armadas" in char.tags


# ── Phase 7 — equipment: equipo.arma.* ───────────────────────────────────────────

def test_armed_faction_gets_a_weapon():
    for i in range(20):
        char = _gen(f"arma-{i}", faccion="fuerzas_armadas")
        assert _tags_with(char.tags, "equipo.arma"), "an armed unit always carries one weapon"


# ── Reproducibility — same seed → identical tags (behaviour-preserving) ──────────

def test_phases_3a7_are_reproducible_by_seed():
    a = _gen("rep", faccion="fuerzas_armadas", rango="recluta")
    b = _gen("rep", faccion="fuerzas_armadas", rango="recluta")
    for prefix in ("atributos", "entrenamiento", "habilidad", "aspecto", "rasgo", "estado", "lealtad", "equipo"):
        assert _tags_with(a.tags, prefix) == _tags_with(b.tags, prefix)
    assert a.tags == b.tags
    assert a.attributes == b.attributes
