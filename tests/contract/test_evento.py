"""Contract tests for POST /personaje/{slug}/evento and /historial (API.md §1)."""

from __future__ import annotations


def _canonize(client, semilla):
    efimero = client.get("/personaje", params={"semilla": semilla}).json()
    return client.post("/canonizar", json=efimero).json()["identidad"]["slug"]


def test_agregar_tag_event_mutates_sheet_and_appends_history(client):
    slug = _canonize(client, "evt-1")
    resp = client.post(
        f"/personaje/{slug}/evento",
        json={"tipo": "agregar_tag", "descripcion": "Gana una condecoración.",
              "metadata": {"valor": "aspecto.veterano_de_campo"}},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "aspecto.veterano_de_campo" in body["tags"]
    assert len(body["historial"]) == 1
    assert body["historial"][0]["tipo"] == "agregar_tag"


def test_mejora_atributo_event_increments_attribute(client):
    slug = _canonize(client, "evt-2")
    before = client.get(f"/personaje/{slug}").json()["atributos"]["men"]
    resp = client.post(
        f"/personaje/{slug}/evento",
        json={"tipo": "mejora_atributo", "descripcion": "Asciende en mente.",
              "metadata": {"atributo": "men", "delta": 1}},
    )
    assert resp.json()["atributos"]["men"] == before + 1


def test_historial_route_returns_appended_milestones(client):
    slug = _canonize(client, "evt-3")
    client.post(
        f"/personaje/{slug}/evento",
        json={"tipo": "combate", "descripcion": "Sobrevive a una emboscada."},
    )
    hist = client.get(f"/personaje/{slug}/historial")
    assert hist.status_code == 200
    assert len(hist.json()) == 1
    assert hist.json()[0]["descripcion"] == "Sobrevive a una emboscada."


def test_event_on_unknown_slug_returns_404(client):
    resp = client.post(
        "/personaje/ZZZZ9999/evento",
        json={"tipo": "combate", "descripcion": "no existe"},
    )
    assert resp.status_code == 404
