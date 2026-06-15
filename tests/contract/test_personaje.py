"""Contract tests for GET /personaje, derived from API.md §1."""

from __future__ import annotations

import re


def test_get_personaje_returns_ephemeral_shape(client):
    resp = client.get("/personaje", params={"faccion": "confederados", "rango": "fusilero"})
    assert resp.status_code == 200
    body = resp.json()

    # An ephemeral has no slug, no history, no canonization stamp.
    assert body["identidad"]["slug"] is None
    assert body["historial"] == []
    assert body["metadatos"]["canonizado_en"] is None
    # Minimum tag and derived fields present (MODEL.md §1).
    assert "estado.disponible" in body["tags"]
    for campo in ("es_canon", "fatiga_max", "moral_max", "fza_aportada", "filiacion"):
        assert campo in body
    assert body["es_canon"] is False


def test_get_personaje_respects_faccion_and_rango(client):
    resp = client.get("/personaje", params={"faccion": "ejercito_rojo", "rango": "tirador_designado"})
    body = resp.json()
    assert "faccion.ejercito_rojo" in body["tags"]
    assert "rango.tirador_designado" in body["tags"]
    # Deterministic attribute table for tirador_designado (generacion-procedural Fase 3).
    assert body["atributos"] == {"fis": 4, "tac": 5, "men": 3}


def test_campos_prunes_response(client):
    resp = client.get("/personaje", params={"campos": "identidad.slug,atributos.fis"})
    assert resp.status_code == 200
    body = resp.json()
    assert set(body.keys()) == {"identidad", "atributos"}
    assert set(body["identidad"].keys()) == {"slug"}
    assert set(body["atributos"].keys()) == {"fis"}


def test_same_seed_reproduces_ephemeral(client):
    params = {"semilla": "alfa-7", "faccion": "confederados", "rango": "fusilero"}
    a = client.get("/personaje", params=params).json()
    b = client.get("/personaje", params=params).json()
    assert a["identidad"]["nombre"] == b["identidad"]["nombre"]
    assert a["atributos"] == b["atributos"]
    assert a["tags"] == b["tags"]


def test_inviable_tag_combo_returns_409(client):
    # Two mutually-exclusive factions cannot coexist on one ephemeral.
    resp = client.get("/personaje", params=[("tag", "faccion.confederados"), ("tag", "faccion.ejercito_rojo")])
    assert resp.status_code == 409


def test_campaign_state_tag_is_inviable_at_birth(client):
    # A fresh ephemeral cannot be required to carry a campaign-only health state.
    resp = client.get("/personaje", params={"tag": "salud.herido"})
    assert resp.status_code == 409
