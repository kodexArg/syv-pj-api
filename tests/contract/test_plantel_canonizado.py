"""Contract tests for the roster sheets and the canonized roster (API.md §2.1, MODEL.md §4)."""

from __future__ import annotations

PLATE = r"^[A-Z0-9]{8}$"


def _bare(entry: dict) -> dict:
    """A roster entry without its fingerprint (API.md «Huella»)."""
    return {k: v for k, v in entry.items() if k != "huella"}


def _hojas(client, **params):
    body = client.get("/plantel", params={"formato": "hoja", **params}).json()
    assert (body["version"], body["contrato"]) == (1, "hoja")
    return body["personajes"]


def test_hoja_format_returns_full_sheets_seated_by_tag(client):
    hojas = _hojas(client, ejercito="Rojo", semilla=7)
    assert len(hojas) == 16
    for numero, hoja in enumerate(hojas, start=1):
        assert f"cadena_de_mando/{numero}" in hoja["tags"]
        assert hoja["identidad"]["slug"] is None
        assert hoja["extras"]["semilla"].isdigit()
        assert {"rol", "especialidad"} <= set(hoja["identidad"])
        assert "apariencia" in hoja
    assert "uniforme/poncho/rojo_bordes_negros" in hojas[0]["tags"]
    assert not any(t.startswith("equipo/vestidura/") for h in hojas for t in h["tags"])


def test_hoja_and_barraca_describe_the_same_roster(client):
    hojas = _hojas(client, semilla=31)
    barraca = client.get("/plantel", params={"semilla": 31}).json()["personajes"]
    assert [int(h["extras"]["semilla"]) for h in hojas] == [b["semilla"] for b in barraca]


def test_canonized_roster_is_empty_before_canonizing(client):
    body = client.get("/plantel", params={"canonizado": 1}).json()
    assert (body["contrato"], body["personajes"]) == ("barraca_syv_pj", [])


def test_canonizing_sheets_fills_the_canonized_roster(client):
    hojas = _hojas(client, ejercito="Confederación", semilla=11)
    slugs = {}
    for hoja in hojas[:3]:
        canon = client.post("/canonizar", json=hoja).json()
        slugs[canon["identidad"]["slug"]] = hoja
    generated = client.get("/plantel", params={"ejercito": "Confederación", "semilla": 11}).json()["personajes"]

    plantel = client.get("/plantel", params={"canonizado": 1}).json()["personajes"]
    assert [p["identidad"]["numero"] for p in plantel] == [17, 18, 19]
    for p, g in zip(plantel, generated[:3]):
        assert p["identidad"]["slug"] in slugs
        # The canonized export is the generated export plus the slug.
        g, p = _bare(g), _bare(p)
        assert {**g, "identidad": {**g["identidad"], "slug": p["identidad"]["slug"]}} == p


def test_canonized_roster_filters_by_ejercito(client):
    rojo = _hojas(client, ejercito="Rojo", semilla=3)[0]
    conf = _hojas(client, ejercito="Confederación", semilla=3)[0]
    client.post("/canonizar", json=rojo)
    client.post("/canonizar", json=conf)
    only_conf = client.get("/plantel", params={"canonizado": 1, "ejercito": "Confederación"}).json()["personajes"]
    assert [p["identidad"]["numero"] for p in only_conf] == [17]


def test_canonizing_a_sheet_twice_is_idempotent(client):
    hoja = _hojas(client, ejercito="Rojo", semilla=5)[4]
    a = client.post("/canonizar", json=hoja).json()["identidad"]["slug"]
    b = client.post("/canonizar", json=hoja).json()["identidad"]["slug"]
    assert a == b
    assert len(client.get("/plantel", params={"canonizado": 1}).json()["personajes"]) == 1


def test_latest_canonized_holds_the_post(client):
    first = _hojas(client, ejercito="Rojo", semilla=1)[0]
    second = _hojas(client, ejercito="Rojo", semilla=2)[0]
    client.post("/canonizar", json=first)
    newer = client.post("/canonizar", json=second).json()["identidad"]["slug"]
    plantel = client.get("/plantel", params={"canonizado": 1}).json()["personajes"]
    assert [(p["identidad"]["numero"], p["identidad"]["slug"]) for p in plantel] == [(1, newer)]


def test_canonized_roster_in_hoja_format_returns_the_full_sheets(client):
    hoja = _hojas(client, ejercito="Rojo", semilla=8)[1]
    slug = client.post("/canonizar", json=hoja).json()["identidad"]["slug"]
    body = client.get("/plantel", params={"canonizado": 1, "formato": "hoja"}).json()
    assert body["contrato"] == "hoja"
    assert [_bare(p) for p in body["personajes"]] == [client.get(f"/personaje/{slug}").json()]


def test_canonized_slug_sheet_carries_the_model_inventory(client):
    hoja = _hojas(client, ejercito="Confederación", semilla=9)[0]
    slug = client.post("/canonizar", json=hoja).json()["identidad"]["slug"]
    ficha = client.get(f"/personaje/{slug}").json()
    assert set(ficha["identidad"]) == {"slug", "nombre", "sobrenombre", "rol", "especialidad", "genero", "edad"}
    assert ficha["identidad"]["rol"] == "Sargento"
    assert set(ficha) >= {
        "identidad", "atributos", "apariencia", "tags", "historia", "historial", "metadatos", "extras",
        "es_canon", "fatiga_max", "moral_max", "fza_aportada", "filiacion",
    }
    assert ficha["es_canon"] is True
    assert "cadena_de_mando/17" in ficha["tags"]


def test_unknown_formato_is_422(client):
    assert client.get("/plantel", params={"formato": "xml"}).status_code == 422


def test_canonized_unknown_ejercito_is_404(client):
    assert client.get("/plantel", params={"canonizado": 1, "ejercito": "Iglesia"}).status_code == 404
