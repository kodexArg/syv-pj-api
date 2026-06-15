"""Contract tests for POST /canonizar and the canonical read routes (API.md §1/§3)."""

from __future__ import annotations

import re

PLATE = re.compile(r"^[A-Z0-9]{8}$")


def test_canonizar_assigns_plate_and_stamp(client):
    efimero = client.get("/personaje", params={"semilla": "canon-1", "faccion": "confederados"}).json()
    resp = client.post("/canonizar", json=efimero)
    assert resp.status_code == 200
    body = resp.json()
    assert PLATE.match(body["identidad"]["slug"])
    assert body["metadatos"]["canonizado_en"] is not None
    assert body["es_canon"] is True


def test_canonizar_is_idempotent_by_seed(client):
    efimero = client.get("/personaje", params={"semilla": "canon-2", "faccion": "ejercito_rojo"}).json()
    first = client.post("/canonizar", json=efimero).json()
    second = client.post("/canonizar", json=efimero).json()
    assert first["identidad"]["slug"] == second["identidad"]["slug"]


def test_canonical_character_is_readable_by_slug(client):
    efimero = client.get("/personaje", params={"semilla": "canon-3"}).json()
    slug = client.post("/canonizar", json=efimero).json()["identidad"]["slug"]

    got = client.get(f"/personaje/{slug}")
    assert got.status_code == 200
    assert got.json()["identidad"]["slug"] == slug


def test_unknown_slug_returns_404(client):
    assert client.get("/personaje/ZZZZ9999").status_code == 404
