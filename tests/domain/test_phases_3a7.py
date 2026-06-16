"""Phases 3-7 (attributes · training · aspects · bonds · equipment) — Planner +
per-parameter resolvers.

Covers each migrated parameter surfacing where the contract expects it
(non-baseline attributes for a ranked faction; entrenamiento./habilidad./aspecto.
/lealtad./equipo.arma. tag prefixes; estado.disponible always present) plus seed
reproducibility of the full tag set — the migration must be behaviour-preserving.
"""

from __future__ import annotations

import asyncio

from personajes.adapters.catalog.files import FileCatalog
from personajes.adapters.prose.stub import StubProseProvider
from personajes.generation.pipeline import generate_character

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
    return [t for t in tags if t == prefix or t.startswith(prefix + "/")]


def _especialidad_tag(tags):
    return next((t for t in tags if t.startswith("especialidad/")), None)


# Generic firearms have no faction/specialty bias; the specialty gate guards them.
_GENERIC_FIREARMS = frozenset(
    {f"equipo/arma/{s}" for s in ("fusil", "pistola_9mm", "rifle", "subfusil")}
)


# ── Phase 3 — attributes ────────────────────────────────────────────────────────

def test_ranked_faction_gets_non_baseline_attributes():
    # sargento's rank table is not the ciudadano baseline {2,2,2}.
    char = _gen("attr", faccion="fuerzas_armadas", rango="sargento")
    triple = (char.attributes.cuerpo, char.attributes.mente, char.attributes.alma)
    assert triple != _BASELINE


def test_attributes_override_from_parameter():
    char = _gen("attr-ovr", faccion="iglesia", rango="canonigo", atributos={"cuerpo": 9, "mente": 9, "alma": 9})
    assert (char.attributes.cuerpo, char.attributes.mente, char.attributes.alma) == (9, 9, 9)


# ── Phase 4 — training: entrenamiento.* and habilidad.* ──────────────────────────

def test_recruit_always_gets_base_training():
    # recluta is keyed in entrenamiento_base_por_rango → deterministic base.
    for i in range(10):
        char = _gen(f"rec-{i}", faccion="fuerzas_armadas", rango="recluta")
        assert _tags_with(char.tags, "entrenamiento")


def test_specialty_skill_surfaces_as_habilidad():
    # habilidad_por_especialidad maps a few specialties to a skill; survey until one rolls.
    seen = False
    for i in range(60):
        char = _gen(f"fa-{i}", faccion="fuerzas_armadas")
        if _tags_with(char.tags, "habilidad"):
            seen = True
            break
    assert seen, "some specialty implies a habilidad tag"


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
        assert "estado/disponible" in char.tags


# ── Phase 6 — bonds: lealtad.* ───────────────────────────────────────────────────

def test_lealtad_tracks_the_faction():
    char = _gen("loy", faccion="fuerzas_armadas")
    assert "lealtad/fuerzas_armadas" in char.tags


# ── Phase 7 — equipment: equipo.arma.* + specialty-gated kit ─────────────────────

def test_combat_specialty_always_carries_a_weapon():
    # The weapon now keys on the specialty gate: every COMBAT-specialty unit is armed.
    surveyed = False
    for i in range(80):
        char = _gen(f"arma-{i}", faccion="fuerzas_armadas")
        esp = _especialidad_tag(char.tags)
        if esp and esp.startswith("especialidad/combate/"):
            surveyed = True
            assert _tags_with(char.tags, "equipo/arma"), "a combat-specialty unit carries a weapon"
    assert surveyed, "the survey drew at least one combat specialty to check"


def test_spiritual_faction_never_gets_a_generic_firearm():
    # Pure spiritual factions (no combat specialties, no firearm bias) draw NO generic
    # firearm — the curandera/shaman is not handed an assault rifle.
    for i in range(60):
        char = _gen(f"spir-{i}", faccion="shipibo_conibo")
        assert not (_GENERIC_FIREARMS & set(char.tags)), "a shaman draws no generic firearm"


def test_thematic_kit_subcategories_are_reachable():
    # ritual reaches spiritual units; medico reaches medics; herramienta reaches oficio.
    reached = {"ritual": False, "medico": False, "herramienta": False}
    for i in range(120):
        for fac in ("shipibo_conibo", "arpistas", "iglesia", "guardianes_de_la_memoria"):
            char = _gen(f"kit-{fac}-{i}", faccion=fac)
            for sub in reached:
                if _tags_with(char.tags, f"equipo/{sub}"):
                    reached[sub] = True
        if all(reached.values()):
            break
    assert all(reached.values()), f"thematic kit subcategories must be reachable: {reached}"


# Slugs of the faction membership an equipo item is biased toward. Subfaction slugs
# count as faction membership (curatores/sanidad belong to iglesia, dns to fuerzas).
def _faction_membership(tags):
    members = set()
    for t in tags:
        if t.startswith("faccion/"):
            members.add(t.split("/", 1)[1])
        elif t.startswith("subfaccion/"):
            members.add(t.split("/", 1)[1])
    return members


# Every catalogued equipo item, indexed by its drawn tag, with its raw sesgo lists.
def _equipo_by_tag():
    index = {}
    for e in CATALOG.categoria("equipo"):
        tag = f"equipo/{e['subcategoria']}/{e['slug']}"
        index[tag] = (set(e.get("sesgo_faccion", [])), set(e.get("sesgo_especialidad", [])))
    return index


def test_no_drawn_equipo_has_a_disjoint_faction_bias():
    # The generalized thematic gate: across every faction, no unit may carry an
    # equipo item whose faction bias is disjoint from {faccion, subfaccion} unless
    # its operative specialty matches instead. A no-sesgo (generic) item is exempt.
    index = _equipo_by_tag()
    facs = sorted(f["slug"] for f in CATALOG.facciones())
    checked = 0
    for fac in facs:
        for i in range(8):
            char = _gen(f"gate-{fac}-{i}", faccion=fac)
            members = _faction_membership(char.tags)
            esp = _especialidad_tag(char.tags)
            for t in _tags_with(char.tags, "equipo"):
                sesgo_fac, sesgo_especialidad = index.get(t, (set(), set()))
                if not sesgo_fac and not sesgo_especialidad:
                    continue  # generic item — drawable by anyone
                checked += 1
                faction_ok = bool(members & sesgo_fac)
                specialty_ok = esp is not None and esp in sesgo_especialidad
                assert faction_ok or specialty_ok, (
                    f"{fac} drew {t} with bias faccion={sesgo_fac} esp={sesgo_especialidad} "
                    f"disjoint from members={members} esp={esp}"
                )
    assert checked, "the survey must exercise at least one thematic item"


def test_medic_specialty_unit_can_draw_a_medico_item():
    # equipo.medico.* must be reachable: a sanidad/curatores medic-specialty unit draws
    # a medico item across a seeded batch (the gate makes it eligible and the ×4
    # subfaction-bias weight surfaces it).
    _MEDIC_ROLES = ("especialidad/oficio/medico", "especialidad/oficio/boticario", "especialidad/oficio/cirujano", "especialidad/paranormal/sanador")
    drew_medico = False
    surveyed_medic = False
    for sub in ("sanidad", "curatores"):
        for i in range(120):
            char = _gen(f"med-{sub}-{i}", faccion="iglesia", subfaccion=sub)
            esp = _especialidad_tag(char.tags)
            if esp in _MEDIC_ROLES:
                surveyed_medic = True
                if _tags_with(char.tags, "equipo/medico"):
                    drew_medico = True
                    break
        if drew_medico:
            break
    assert surveyed_medic, "the survey drew at least one medic-specialty unit to check"
    assert drew_medico, "a medic-specialty unit must be able to draw an equipo/medico/* item"


# ── Reproducibility — same seed → identical tags (behaviour-preserving) ──────────

def test_phases_3a7_are_reproducible_by_seed():
    a = _gen("rep", faccion="fuerzas_armadas", rango="recluta")
    b = _gen("rep", faccion="fuerzas_armadas", rango="recluta")
    for prefix in ("atributos", "entrenamiento", "habilidad", "aspecto", "rasgo", "estado", "lealtad", "equipo"):
        assert _tags_with(a.tags, prefix) == _tags_with(b.tags, prefix)
    assert a.tags == b.tags
    assert a.attributes == b.attributes
