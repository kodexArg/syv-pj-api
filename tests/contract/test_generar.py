"""Contract tests for GET /generar, derived from API.md §2."""

from __future__ import annotations


def test_generar_returns_same_payload_shape_as_personaje(client):
    resp = client.get("/generar", params={"faccion": "confederados", "rango": "recluta"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["identidad"]["slug"] is None
    assert "estado.disponible" in body["tags"]
    assert "es_canon" in body


def test_generar_writes_prose_between_120_and_200_words(client):
    body = client.get("/generar", params={"semilla": "prosa-1"}).json()
    assert body["historia"] is not None
    palabras = len(body["historia"].split())
    assert 120 <= palabras <= 200


def test_generar_accepts_required_tag_and_carries_it(client):
    body = client.get("/generar", params={"tag": "aspecto.terco"}).json()
    assert "aspecto.terco" in body["tags"]
