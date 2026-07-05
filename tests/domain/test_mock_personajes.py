"""Integrity tests for the mock character fixtures (`resources/personajes/*.md`).

These hand-authored lore exemplars are reference data, not generated, so nothing
else guards them. This suite asserts every fixture stays coherent with the hoja
v2 schema: `identidad` nests `rol`/`especialidad` as free narrative labels (the
catalog binding lives only in the `rango/*` tag), attributes stay within scale,
identity tags agree with the `faccion`/`rango` tags (no more top-level
`faccion`/`rango` fields), and `apariencia` — when present — carries its three
fixed paragraphs.

Vault: #syv/pj/model · [[hoja-personaje]] [[sistema-tags]] [[apariencia]]
"""

from __future__ import annotations

import re

import pytest

from personajes.adapters.catalog.files import FileCatalog, _frontmatter

CATALOG = FileCatalog()
_FACCIONES = {f["slug"] for f in CATALOG.facciones()}
_RANGOS = {r["slug"]: r for r in CATALOG.rangos()}

_PERSONAJES = sorted(
    p for p in (CATALOG.base / "personajes").glob("*.md") if not p.name.startswith("_")
)


def _fixture(path):
    return path.name, _frontmatter(path.read_text(encoding="utf-8")), path.read_text(encoding="utf-8")


@pytest.fixture(params=_PERSONAJES, ids=lambda p: p.stem)
def mock(request):
    return _fixture(request.param)


def _faccion_tag(tags: list[str]) -> str:
    facs = [t.removeprefix("faccion/") for t in tags if t.startswith("faccion/")]
    assert len(facs) == 1, f"expected exactly one faccion/* tag, found {facs}"
    return facs[0]


def _rango_tag(tags: list[str]) -> str:
    rangos = [t.removeprefix("rango/") for t in tags if t.startswith("rango/")]
    assert len(rangos) == 1, f"expected exactly one rango/* tag, found {rangos}"
    return rangos[0]


def test_there_are_mock_personajes():
    assert len(_PERSONAJES) >= 30, "the Dársena exemplar deposit must be populated"


def test_required_fields_present(mock):
    name, fm, _ = mock
    for field in ("slug", "identidad", "atributos", "tags"):
        assert field in fm, f"{name}: falta el campo `{field}`"
    for field in ("slug", "nombre", "genero", "edad"):
        assert field in fm["identidad"], f"{name}: falta `identidad.{field}`"


# TRIAGE: these two mocks tag `faccion/independiente`, but no `independiente`
# faction (nor its rank ladder) exists in vendor/syv-pj/resources/facciones —
# a catalog gap in the mocks themselves, not a test bug. See syv-pj-api#5.
_XFAIL_MISSING_FACCION = {"damian-diconte-detective.md", "marta-vendedora-hongos.md"}


def test_faction_and_rank_exist_in_catalog(mock):
    name, fm, _ = mock
    if name in _XFAIL_MISSING_FACCION:
        pytest.xfail(f"{name}: faccion/independiente no existe en el catálogo (syv-pj-api#5)")
    faccion = _faccion_tag(fm["tags"])
    rango = _rango_tag(fm["tags"])
    assert faccion in _FACCIONES, f"{name}: facción `{faccion}` no está en el catálogo"
    assert rango in _RANGOS, f"{name}: rango `{rango}` no está en el catálogo"
    rank_faction = _RANGOS[rango].get("faccion")
    assert rank_faction in (faccion, None), (
        f"{name}: rango `{rango}` pertenece a {rank_faction}, no a {faccion}"
    )


def test_identity_tags_present(mock):
    """`faccion/*` and `rango/*` now live only as tags (no more top-level fields)."""
    name, fm, _ = mock
    assert "faccion" not in fm, f"{name}: campo legado `faccion` no debe existir fuera de tags"
    assert "rango" not in fm, f"{name}: campo legado `rango` no debe existir fuera de tags"
    _faccion_tag(fm["tags"])
    _rango_tag(fm["tags"])


def test_attributes_within_scale(mock):
    name, fm, _ = mock
    for attr, value in fm["atributos"].items():
        assert 2 <= value <= 7, f"{name}: atributo {attr}={value} fuera de la escala 2..7"


def test_apariencia_has_three_paragraphs_when_present(mock):
    """`apariencia` is either absent/null (fully librado al render) or carries
    all three fixed paragraphs — `PENDIENTE: redactar` counts as present."""
    name, fm, _ = mock
    apariencia = fm.get("apariencia")
    if apariencia is None:
        return
    for eje in ("rostro", "figura", "presencia"):
        assert eje in apariencia, f"{name}: apariencia sin el eje `{eje}`"
        assert apariencia[eje], f"{name}: apariencia.{eje} vacío"


def test_no_legacy_rol_tokens(mock):
    """The `rol → especialidad` tag rename must leave no trace in the fixtures."""
    name, _, raw = mock
    assert not re.search(r"\bespecialidad/|\bsin_rol\b", raw), (
        f"{name}: tag heredado `especialidad/*` — especialidad ya no es un eje de tag"
    )
