"""Integrity tests for the mock character fixtures (`resources/personajes/*.md`).

These hand-authored lore exemplars are reference data, not generated, so nothing
else guards them. This suite asserts every fixture stays coherent with the
catalog and with the `especialidad` model: faction/rank exist, the required
identity tags are present, and `especialidad` (the field) agrees with its
`especialidad/*` tag and the catalog — catching drift on any future edit.

Vault: #syv/pj/model · [[MODEL]] [[sistema-tags]]
"""

from __future__ import annotations

import re

import pytest

from personajes.adapters.catalog.files import FileCatalog, _frontmatter

CATALOG = FileCatalog()
_FACCIONES = {f["slug"] for f in CATALOG.facciones()}
_RANGOS = {r["slug"]: r for r in CATALOG.rangos()}
_ESPECIALIDADES = {e["slug"] for pool in CATALOG.especialidades().values() for e in pool}

_PERSONAJES = sorted(
    p for p in (CATALOG.base / "personajes").glob("*.md") if not p.name.startswith("_")
)


def _fixture(path):
    return path.name, _frontmatter(path.read_text(encoding="utf-8")), path.read_text(encoding="utf-8")


@pytest.fixture(params=_PERSONAJES, ids=lambda p: p.stem)
def mock(request):
    return _fixture(request.param)


def test_there_are_mock_personajes():
    assert len(_PERSONAJES) >= 30, "the Dársena exemplar deposit must be populated"


def test_required_fields_present(mock):
    name, fm, _ = mock
    for field in ("slug", "nombre", "faccion", "rango", "genero", "atributos", "tags"):
        assert field in fm, f"{name}: falta el campo `{field}`"


def test_faction_and_rank_exist_in_catalog(mock):
    name, fm, _ = mock
    assert fm["faccion"] in _FACCIONES, f"{name}: facción `{fm['faccion']}` no está en el catálogo"
    assert fm["rango"] in _RANGOS, f"{name}: rango `{fm['rango']}` no está en el catálogo"
    rank_faction = _RANGOS[fm["rango"]].get("faccion")
    assert rank_faction in (fm["faccion"], None), (
        f"{name}: rango `{fm['rango']}` pertenece a {rank_faction}, no a {fm['faccion']}"
    )


def test_identity_tags_match_fields(mock):
    name, fm, _ = mock
    tags = fm["tags"]
    assert f"faccion/{fm['faccion']}" in tags, f"{name}: falta tag faccion/{fm['faccion']}"
    assert f"rango/{fm['rango']}" in tags, f"{name}: falta tag rango/{fm['rango']}"


def test_attributes_within_scale(mock):
    name, fm, _ = mock
    for attr, value in fm["atributos"].items():
        assert 2 <= value <= 7, f"{name}: atributo {attr}={value} fuera de la escala 2..7"


def test_especialidad_field_agrees_with_tag_and_catalog(mock):
    """`especialidad` (the field) and the `especialidad/*` tag must be two views of
    the same fact, and that specialty must exist in the catalog. `null` ⇒ no tag."""
    name, fm, _ = mock
    especialidad = fm.get("especialidad")
    esp_tags = [t for t in fm["tags"] if t.startswith("especialidad/")]
    if especialidad is None:
        assert not esp_tags, f"{name}: especialidad=null pero lleva el tag {esp_tags}"
        return
    assert len(esp_tags) == 1, f"{name}: especialidad `{especialidad}` con tags {esp_tags}"
    tag = esp_tags[0]
    assert tag.replace("/", "-") == especialidad, (
        f"{name}: el campo `{especialidad}` no corresponde al tag `{tag}`"
    )
    assert tag in _ESPECIALIDADES, f"{name}: la especialidad `{tag}` no existe en el catálogo"


def test_no_legacy_rol_tokens(mock):
    """The `rol → especialidad` rename must leave no trace in the fixtures."""
    name, _, raw = mock
    assert not re.search(r"\brol[-/]|\bsin_rol\b", raw), f"{name}: token heredado del eje `rol`"
