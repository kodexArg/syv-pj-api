"""Contract tests for GET /generar, derived from API.md §2."""

from __future__ import annotations


def test_generar_returns_same_payload_shape_as_personaje(client):
    resp = client.get("/generar", params={"faccion": "confederados", "rango": "recluta"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["identidad"]["slug"] is None
    assert "estado/disponible" in body["tags"]
    assert "es_canon" in body


def test_generar_writes_prose_between_120_and_200_words(client):
    body = client.get("/generar", params={"semilla": "prosa-1"}).json()
    assert body["historia"] is not None
    palabras = len(body["historia"].split())
    assert 120 <= palabras <= 200


def test_generar_accepts_required_tag_and_carries_it(client):
    body = client.get("/generar", params={"tag": "aspecto/terco"}).json()
    assert "aspecto/terco" in body["tags"]


def test_generar_pins_required_especialidad(client):
    for i in range(12):
        body = client.get("/generar", params={
            "faccion": "fuerzas_armadas", "rango": "sargento", "semilla": f"pin-{i}",
            "tag": "especialidad/combate/lider",
        }).json()
        especialidades = [t for t in body["tags"] if t.startswith("especialidad/")]
        assert especialidades == ["especialidad/combate/lider"]
        assert body["identidad"]["especialidad"] in {"Líder de Escuadra", "Jefe de Equipo"}


def test_generar_pins_required_subfaccion(client):
    body = client.get("/generar", params={
        "faccion": "fuerzas_armadas", "semilla": "sub-pin", "tag": "subfaccion/rtu",
    }).json()
    subfacciones = [t for t in body["tags"] if t.startswith("subfaccion/")]
    assert subfacciones == ["subfaccion/rtu"]


def test_generar_rejects_two_required_especialidades(client):
    resp = client.get("/generar", params={
        "faccion": "fuerzas_armadas",
        "tag": ["especialidad/combate/lider", "especialidad/combate/fusilero"],
    })
    assert resp.status_code == 409


def test_generar_accepts_ejercito_regular_for_both_armies(client):
    for faccion in ("fuerzas_armadas", "ejercito_rojo"):
        body = client.get("/generar", params={
            "faccion": faccion, "semilla": f"reg-{faccion}", "tag": "subfaccion/ejercito_regular",
        }).json()
        assert [t for t in body["tags"] if t.startswith("subfaccion/")] == ["subfaccion/ejercito_regular"]
        assert f"faccion/{faccion}" in body["tags"]


def test_generar_never_draws_ejercito_regular_freely(client):
    for i in range(40):
        body = client.get("/generar", params={"faccion": "fuerzas_armadas", "semilla": f"libre-{i}"}).json()
        assert "subfaccion/ejercito_regular" not in body["tags"]


def test_squad_post_names_its_specialty_from_the_army_pool(client):
    body = client.get("/generar", params={
        "faccion": "fuerzas_armadas", "rango": "cabo_primero", "semilla": "pool",
        "tag": ["subfaccion/ejercito_regular", "especialidad/combate/fusilero"],
    }).json()
    assert body["identidad"]["especialidad"] == "Fusilero"
