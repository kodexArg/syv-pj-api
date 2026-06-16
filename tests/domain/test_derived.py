"""Derived fields follow MODEL.md §1 exactly."""

from __future__ import annotations

from personajes.domain.derived import compute_all
from personajes.domain.entities import Attributes, Character, Identity, Metadata


def _character(tags, cuerpo=3, mente=3, alma=4, canonizado=None):
    return Character(
        identity=Identity(name="Test", gender="otro", age=30),
        attributes=Attributes(cuerpo=cuerpo, mente=mente, alma=alma),
        metadata=Metadata(creado_en="t0", canonizado_en=canonizado),
        tags=list(tags),
    )


def test_fatiga_and_moral_max():
    derived = compute_all(_character([], cuerpo=3, alma=4))
    assert derived["fatiga_max"] == 7   # cuerpo + alma
    assert derived["moral_max"] == 4    # alma


def test_es_canon_tracks_canonization_stamp():
    assert compute_all(_character([]))["es_canon"] is False
    assert compute_all(_character([], canonizado="2026-06-14T00:00:00Z"))["es_canon"] is True


def test_fza_aportada_from_combat_role():
    assert compute_all(_character(["especialidad/combate/heroe"]))["fza_aportada"] == 3
    assert compute_all(_character(["especialidad/combate/lider"]))["fza_aportada"] == 2
    assert compute_all(_character(["especialidad/combate/tirador"]))["fza_aportada"] == 1
    assert compute_all(_character([]))["fza_aportada"] == 1


def test_filiacion_needs_both_faccion_and_rango():
    assert compute_all(_character(["faccion/confederados"]))["filiacion"] is None
    full = compute_all(_character(["faccion/confederados", "rango/fusilero"]))["filiacion"]
    assert full == {"faccion": "confederados", "rango": "fusilero"}
