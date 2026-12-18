"""Contract tests for squads and armies (API.md §6, MODEL.md §4–§5)."""

from __future__ import annotations


def _canon(client, ejercito="Rojo", semilla=7):
    hojas = client.get("/plantel", params={"formato": "hoja", "ejercito": ejercito, "semilla": semilla}).json()["personajes"]
    return client.post("/canonizar", json=hojas).json()


def _slug_by_rango(sheets, rango):
    return next(s["identidad"]["slug"] for s in sheets if f"rango/{rango}" in s["tags"])


def test_ejercitos_catalog(client):
    body = client.get("/ejercitos").json()
    assert [(e["slug"], e["nombre"], e["desde"]) for e in body] == [("rojo", "Rojo", 1), ("confederacion", "Confederación", 17)]
    assert all(e["escuadras"] == [] for e in body)


def test_create_from_template_copies_16_posts(client):
    resp = client.post("/escuadras", params={"desde": "ejercito_rojo"}, json={"nombre": "Primera"})
    assert resp.status_code == 200
    squad = resp.json()
    assert squad["ejercito"] == "rojo" and squad["nombre"] == "Primera"
    assert [p["orden"] for p in squad["puestos"]] == list(range(1, 17))
    assert squad["puestos"][0]["rango"] == "lider_revolucionario"
    assert squad["metadatos"]["canonizado_en"] is None
    assert client.get(f"/escuadra/{squad['slug']}").json() == squad


def test_create_validation(client):
    assert client.post("/escuadras", params={"desde": "nope"}).status_code == 404
    assert client.post("/escuadras", json={"nombre": "x", "ejercito": "iglesia", "puestos": [{"orden": 1}]}).status_code == 422
    assert client.post("/escuadras", json={"ejercito": "rojo", "puestos": []}).status_code == 422
    dup = [{"orden": 1}, {"orden": 1}]
    assert client.post("/escuadras", json={"ejercito": "rojo", "puestos": dup}).status_code == 422
    too_many = [{"orden": i} for i in range(1, 18)]
    assert client.post("/escuadras", json={"ejercito": "rojo", "puestos": too_many}).status_code == 422


def test_seven_post_squad(client):
    body = {"nombre": "Siete", "ejercito": "confederacion", "puestos": [{"orden": i, "nombre": f"P{i}"} for i in range(1, 8)]}
    squad = client.post("/escuadras", json=body).json()
    assert len(squad["puestos"]) == 7


def test_assignment_validates_rank_constraints_and_uniqueness(client):
    sheets = _canon(client)
    squad = client.post("/escuadras", params={"desde": "ejercito_rojo"}).json()
    slug = squad["slug"]
    lider = _slug_by_rango(sheets, "lider_revolucionario")
    cabo = _slug_by_rango(sheets, "cabo")

    wrong = client.put(f"/escuadra/{slug}/puesto/1", json={"personaje": cabo})
    assert wrong.status_code == 409 and "rango" in wrong.json()["detail"]
    ok = client.put(f"/escuadra/{slug}/puesto/1", json={"personaje": lider})
    assert ok.status_code == 200 and ok.json()["puestos"][0]["personaje"] == lider

    other = client.post("/escuadras", params={"desde": "ejercito_rojo"}).json()["slug"]
    taken = client.put(f"/escuadra/{other}/puesto/1", json={"personaje": lider})
    assert taken.status_code == 409 and slug in taken.json()["detail"]

    assert client.put(f"/escuadra/{slug}/puesto/1", json={"personaje": None}).json()["puestos"][0]["personaje"] is None
    assert client.put(f"/escuadra/{other}/puesto/1", json={"personaje": lider}).status_code == 200
    assert client.put(f"/escuadra/{slug}/puesto/99", json={"personaje": None}).status_code == 404
    assert client.put(f"/escuadra/{slug}/puesto/1", json={"personaje": "NOPE0000"}).status_code == 409


def test_squad_and_post_constraints(client):
    sheets = _canon(client, "Confederación", 3)
    camisa = [s for s in sheets if "uniforme/torso/camisa" in s["tags"]]
    remera = [s for s in sheets if "uniforme/torso/remera" in s["tags"]]
    body = {
        "nombre": "Solo camisas",
        "ejercito": "confederacion",
        "restricciones": {"tags": ["uniforme/torso/camisa"]},
        "puestos": [{"orden": i, "nombre": f"P{i}"} for i in range(1, 17)],
    }
    slug = client.post("/escuadras", json=body).json()["slug"]
    if remera:
        resp = client.put(f"/escuadra/{slug}/puesto/1", json={"personaje": remera[0]["identidad"]["slug"]})
        assert resp.status_code == 409 and "uniforme/torso/camisa" in resp.json()["detail"]
    assert client.put(f"/escuadra/{slug}/puesto/2", json={"personaje": camisa[0]["identidad"]["slug"]}).status_code == 200

    rojo = _canon(client, "Rojo", 3)[0]["identidad"]["slug"]
    resp = client.put(f"/escuadra/{slug}/puesto/3", json={"personaje": rojo})
    assert resp.status_code == 409 and "facción" in resp.json()["detail"]

    body["puestos"][3]["restricciones"] = {"genero": "femenino"}
    body["restricciones"] = {}
    slug2 = client.post("/escuadras", json=body).json()["slug"]
    varon = next(s for s in sheets if s["identidad"]["genero"] == "masculino" and s not in camisa[:1])
    resp = client.put(f"/escuadra/{slug2}/puesto/4", json={"personaje": varon["identidad"]["slug"]})
    assert resp.status_code == 409 and "puesto 4" in resp.json()["detail"]


def test_unknown_filter_key_is_422(client):
    body = {"ejercito": "rojo", "restricciones": {"color": "violeta"}, "puestos": [{"orden": 1}]}
    assert client.post("/escuadras", json=body).status_code == 422


def test_canonized_squad_is_frozen_and_listed(client):
    sheets = _canon(client)
    squad = client.post("/escuadras", params={"desde": "ejercito_rojo"}).json()
    slug = squad["slug"]
    client.put(f"/escuadra/{slug}/puesto/1", json={"personaje": _slug_by_rango(sheets, "lider_revolucionario")})
    canon = client.post(f"/escuadra/{slug}/canonizar").json()
    assert canon["metadatos"]["canonizado_en"]
    assert client.post(f"/escuadra/{slug}/canonizar").json() == canon
    assert client.put(f"/escuadra/{slug}/puesto/2", json={"personaje": None}).status_code == 409
    assert client.put(f"/escuadra/{slug}", json={"ejercito": "rojo", "puestos": [{"orden": 1}]}).status_code == 409
    assert client.delete(f"/escuadra/{slug}").status_code == 409
    assert client.get("/ejercitos").json()[0]["escuadras"] == [slug]
    assert [s["slug"] for s in client.get("/escuadras", params={"canonizada": 1}).json()] == [slug]
    assert client.get("/escuadras", params={"ejercito": "confederacion"}).json() == []


def test_replace_and_delete_draft(client):
    slug = client.post("/escuadras", params={"desde": "fuerzas_armadas"}).json()["slug"]
    body = {"nombre": "Nueva", "ejercito": "confederacion", "puestos": [{"orden": 1, "nombre": "Jefe"}]}
    replaced = client.put(f"/escuadra/{slug}", json=body).json()
    assert (replaced["nombre"], len(replaced["puestos"])) == ("Nueva", 1)
    assert client.delete(f"/escuadra/{slug}").status_code == 204
    assert client.get(f"/escuadra/{slug}").status_code == 404


def test_asignado_filter_in_listing(client):
    sheets = _canon(client)
    lider = _slug_by_rango(sheets, "lider_revolucionario")
    slug = client.post("/escuadras", params={"desde": "ejercito_rojo"}).json()["slug"]
    client.put(f"/escuadra/{slug}/puesto/1", json={"personaje": lider})
    asignados = client.get("/personajes", params={"asignado": 1}).json()
    libres = client.get("/personajes", params={"asignado": 0}).json()
    assert [p["identidad"]["slug"] for p in asignados["personajes"]] == [lider]
    assert libres["total"] == 15


def test_canonized_roster_comes_from_the_latest_canonized_squad(client):
    sheets = _canon(client)
    lider = _slug_by_rango(sheets, "lider_revolucionario")
    cabo = _slug_by_rango(sheets, "cabo")
    body = {
        "nombre": "Dos",
        "ejercito": "rojo",
        "puestos": [
            {"orden": 1, "nombre": "Jefe", "rango": "lider_revolucionario"},
            {"orden": 2, "nombre": "Segundo"},
            {"orden": 3, "nombre": "Vacante"},
        ],
    }
    slug = client.post("/escuadras", json=body).json()["slug"]
    client.put(f"/escuadra/{slug}/puesto/1", json={"personaje": lider})
    client.put(f"/escuadra/{slug}/puesto/2", json={"personaje": cabo})
    client.post(f"/escuadra/{slug}/canonizar")

    plantel = client.get("/plantel", params={"canonizado": 1, "ejercito": "Rojo"}).json()["personajes"]
    assert [(p["identidad"]["numero"], p["identidad"]["nombre"], p["identidad"]["slug"]) for p in plantel] == [
        (1, "Jefe", lider),
        (2, "Segundo", cabo),
    ]
    assert plantel[0]["uniforme"]["poncho"] == "Rojo bordes negros"
    # The other army has no squad: it falls back to seated sheets (none canonized here).
    assert client.get("/plantel", params={"canonizado": 1, "ejercito": "Confederación"}).json()["personajes"] == []
