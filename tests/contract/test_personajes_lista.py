"""Contract tests for GET /personajes, POST /canonizar in batch and the portrait (API.md §1)."""

from __future__ import annotations

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64


def _hojas(client, ejercito="Rojo", semilla=7):
    return client.get("/plantel", params={"formato": "hoja", "ejercito": ejercito, "semilla": semilla}).json()["personajes"]


def _canonize_all(client, hojas):
    resp = client.post("/canonizar", json=hojas)
    assert resp.status_code == 200
    return resp.json()


def test_batch_canonization_returns_sheets_in_order_and_is_idempotent(client):
    hojas = _hojas(client)[:5]
    first = _canonize_all(client, hojas)
    assert [c["identidad"]["nombre"] for c in first] == [h["identidad"]["nombre"] for h in hojas]
    assert all(c["es_canon"] for c in first)
    again = _canonize_all(client, hojas)
    assert [c["identidad"]["slug"] for c in again] == [c["identidad"]["slug"] for c in first]


def test_batch_over_100_is_422(client):
    hoja = _hojas(client)[0]
    assert client.post("/canonizar", json=[hoja] * 101).status_code == 422


def test_list_is_paged_and_newest_first(client):
    _canonize_all(client, _hojas(client))
    page = client.get("/personajes", params={"por_pagina": 5, "pagina": 2}).json()
    assert (page["total"], page["pagina"], page["por_pagina"]) == (16, 2, 5)
    assert len(page["personajes"]) == 5
    todas = client.get("/personajes").json()["personajes"]
    fechas = [p["metadatos"]["canonizado_en"] for p in todas]
    assert fechas == sorted(fechas, reverse=True)


def test_list_filters_combine(client):
    _canonize_all(client, _hojas(client, "Rojo"))
    _canonize_all(client, _hojas(client, "Confederación"))
    assert client.get("/personajes", params={"ejercito": "confederacion"}).json()["total"] == 16
    assert client.get("/personajes", params={"faccion": "ejercito_rojo"}).json()["total"] == 16
    sargentos = client.get("/personajes", params={"rango": "sargento"}).json()
    assert sargentos["total"] == 1 and "rango/sargento" in sargentos["personajes"][0]["tags"]
    for p in client.get("/personajes", params={"edad_min": 25, "edad_max": 35, "cuerpo_min": 3}).json()["personajes"]:
        assert 25 <= p["identidad"]["edad"] <= 35 and p["atributos"]["cuerpo"] >= 3
    camisa = client.get("/personajes", params={"tag": ["uniforme/torso/camisa", "faccion/fuerzas_armadas"]}).json()
    assert camisa["total"] >= 1
    assert all("uniforme/torso/camisa" in p["tags"] for p in camisa["personajes"])


def test_list_rejects_bad_paging(client):
    assert client.get("/personajes", params={"por_pagina": 201}).status_code == 422
    assert client.get("/personajes", params={"pagina": 0}).status_code == 422
    assert client.get("/personajes", params={"edad_min": "x"}).status_code == 422


def test_portrait_upload_serve_and_filter(client):
    slug = _canonize_all(client, _hojas(client)[:2])[0]["identidad"]["slug"]
    assert client.get(f"/personaje/{slug}/retrato").status_code == 404
    resp = client.put(f"/personaje/{slug}/retrato", content=PNG, headers={"Content-Type": "image/png"})
    assert resp.status_code == 200
    assert resp.json()["retrato"] == f"/personaje/{slug}/retrato"
    img = client.get(f"/personaje/{slug}/retrato")
    assert (img.status_code, img.headers["content-type"], img.content) == (200, "image/png", PNG)
    con = client.get("/personajes", params={"foto": 1}).json()
    sin = client.get("/personajes", params={"foto": 0}).json()
    assert [p["identidad"]["slug"] for p in con["personajes"]] == [slug]
    assert sin["total"] == 1


def test_portrait_errors(client):
    slug = _canonize_all(client, _hojas(client)[:1])[0]["identidad"]["slug"]
    assert client.put("/personaje/NOPE0000/retrato", content=PNG, headers={"Content-Type": "image/png"}).status_code == 404
    assert client.put(f"/personaje/{slug}/retrato", content=b"x", headers={"Content-Type": "text/plain"}).status_code == 415
    big = b"0" * (5 * 1024 * 1024 + 1)
    assert client.put(f"/personaje/{slug}/retrato", content=big, headers={"Content-Type": "image/jpeg"}).status_code == 413
