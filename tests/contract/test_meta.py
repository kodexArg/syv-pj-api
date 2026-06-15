"""Contract tests for the /meta/* routes, derived from API.md §4-5."""

from __future__ import annotations

import re

PLATE = re.compile(r"^[A-Z0-9]{8}$")


def test_meta_facciones(client):
    resp = client.get("/meta/facciones")
    assert resp.status_code == 200
    slugs = {f["slug"] for f in resp.json()}
    assert {"confederados", "ejercito_rojo"} <= slugs
    for f in resp.json():
        assert set(f.keys()) == {"slug", "nombre", "descripcion"}


def test_meta_rangos_carries_attribute_table_and_cultural_role(client):
    resp = client.get("/meta/rangos")
    assert resp.status_code == 200
    entradas = resp.json()
    tirador = next(e for e in entradas if e["slug"] == "tirador_designado" and e["faccion"] == "ejercito_rojo")
    assert tirador["atributos_base"] == {"fis": 4, "tac": 5, "men": 3}
    assert tirador["rol_cultural"] == "Francotirador de Partido"


def test_meta_tipos_hito_is_open_list(client):
    resp = client.get("/meta/tipos_hito")
    assert resp.status_code == 200
    assert "ascenso" in resp.json()


def test_meta_encuentro_nuevo_returns_unique_plate(client):
    a = client.get("/meta/encuentro/nuevo").json()["patente"]
    b = client.get("/meta/encuentro/nuevo").json()["patente"]
    assert PLATE.match(a) and PLATE.match(b)
    assert a != b


def test_meta_generic_category(client):
    resp = client.get("/meta/aspecto")
    assert resp.status_code == 200
    slugs = {e["slug"] for e in resp.json()}
    assert "vanguardia" in slugs


def test_meta_subcategory_filter(client):
    resp = client.get("/meta/equipo/arma")
    assert resp.status_code == 200
    assert resp.json()
    assert all(e["subcategoria"] == "arma" for e in resp.json())
