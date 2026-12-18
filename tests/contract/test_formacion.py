"""Contract tests for the Formación view: facets and aliases, `aspecto`, `GET /aspecto` (API.md §1)."""

from __future__ import annotations

GODOT_STEPS = {"cabeza", "calzado", "tela", "pantalon", "torso", "color_torso", "mangas", "poncho", "chaleco", "hombros"}


def _canon(client, ejercito="Rojo", semilla=7):
    hojas = client.get("/plantel", params={"formato": "hoja", "ejercito": ejercito, "semilla": semilla}).json()["personajes"]
    return client.post("/canonizar", json=hojas).json()


def test_facets_count_the_filtered_set(client):
    _canon(client, "Rojo")
    _canon(client, "Confederación")
    body = client.get("/personajes", params={"por_pagina": 5}).json()
    f = body["facetas"]
    assert f["ejercito"] == {"rojo": 16, "confederacion": 16}
    assert sum(f["puesto"].values()) == 32 and f["puesto"]["Sargento"] == 2
    assert sum(f["cabeza"].values()) == 32 and sum(f["piel"].values()) == 32
    assert f["escuadra"] == {"libre": 32}
    only_conf = client.get("/personajes", params={"ejercito": "confederacion"}).json()["facetas"]
    assert only_conf["ejercito"] == {"confederacion": 16}


def test_aliases_filter_like_tags(client):
    sheets = _canon(client, "Confederación")
    piel = next(t.split("/")[1] for t in sheets[0]["tags"] if t.startswith("piel/"))
    cabeza = sheets[0]["aspecto"]["cabeza"]
    by_alias = client.get("/personajes", params={"piel": piel, "cabeza": cabeza}).json()
    by_tag = client.get("/personajes", params={"tag": [f"piel/{piel}", f"uniforme/cabeza/{cabeza.lower()}"]}).json()
    assert by_alias["total"] == by_tag["total"] >= 1
    assert client.get("/personajes", params={"puesto": "Sargento"}).json()["total"] == 1
    nombre = sheets[3]["identidad"]["nombre"].split()[0].upper()
    assert sheets[3]["identidad"]["slug"] in [p["identidad"]["slug"] for p in client.get("/personajes", params={"q": nombre}).json()["personajes"]]


def test_escuadra_filter_and_facet(client):
    sheets = _canon(client)
    lider = next(s["identidad"]["slug"] for s in sheets if "rango/lider_revolucionario" in s["tags"])
    squad = client.post("/escuadras", params={"desde": "ejercito_rojo"}).json()["slug"]
    client.put(f"/escuadra/{squad}/puesto/1", json={"personaje": lider})
    body = client.get("/personajes", params={"escuadra": squad}).json()
    assert [p["identidad"]["slug"] for p in body["personajes"]] == [lider]
    assert client.get("/personajes").json()["facetas"]["escuadra"] == {"libre": 15, squad: 1}


def test_cursor_walks_all_pages(client):
    _canon(client)
    seen, cursor = [], None
    while True:
        params = {"por_pagina": 6, **({"cursor": cursor} if cursor else {})}
        body = client.get("/personajes", params=params).json()
        seen += [p["identidad"]["slug"] for p in body["personajes"]]
        cursor = body["cursor_siguiente"]
        if cursor is None:
            break
    assert len(seen) == len(set(seen)) == 16
    assert client.get("/personajes", params={"cursor": "x"}).status_code == 422


def test_every_sheet_carries_its_godot_aspect(client):
    sheet = _canon(client)[0]
    aspecto = sheet["aspecto"]
    assert GODOT_STEPS <= set(aspecto)
    assert (aspecto["sexo"], aspecto["plantilla"]) in {("Chica", "eva"), ("Chico", "peron")}
    assert 0 <= aspecto["piel"] <= 5 and "peinado" in aspecto
    barraca = client.get("/plantel", params={"canonizado": 1}).json()["personajes"][0]
    assert {k: v for k, v in aspecto.items() if k in barraca["uniforme"]} == barraca["uniforme"]
    assert client.get(f"/personaje/{sheet['identidad']['slug']}").json()["aspecto"] == aspecto


def test_aspect_is_null_outside_the_game_armies(client):
    body = client.get("/personaje", params={"faccion": "iglesia", "semilla": "1"}).json()
    assert body["aspecto"] is None


def test_aspecto_draw_keeps_pinned_pieces(client):
    params = {"ejercito": "confederacion", "puesto": "Sargento", "semilla": 7, "fijo": ["cabeza:Gorra", "torso:camisa"]}
    body = client.get("/aspecto", params=params).json()
    assert (body["aspecto"]["cabeza"], body["aspecto"]["torso"]) == ("Gorra", "Camisa")
    assert body["aspecto"]["cabeza_variante"] == "Gorra verde"
    assert body["aspecto"]["mangas"] in {"Arremangada", "Larga"}
    assert "uniforme/cabeza/gorra" in body["tags"]
    assert client.get("/aspecto", params=params).json() == body


def test_aspecto_pins_force_compatible_rest(client):
    for semilla in range(20):
        body = client.get("/aspecto", params={"ejercito": "rojo", "semilla": semilla, "fijo": "poncho:Negro"}).json()
        assert body["aspecto"]["chaleco"] == "Ninguno"


def test_aspecto_errors(client):
    assert client.get("/aspecto", params={"ejercito": "iglesia"}).status_code == 404
    assert client.get("/aspecto", params={"ejercito": "rojo", "puesto": "Papa"}).status_code == 404
    assert client.get("/aspecto", params={"ejercito": "rojo", "fijo": "sombrero:Galera"}).status_code == 422
    assert client.get("/aspecto", params={"ejercito": "rojo", "fijo": "cabeza:Galera"}).status_code == 422
    # The Confederación cryptographer always wears the white cap.
    resp = client.get("/aspecto", params={"ejercito": "confederacion", "puesto": "Criptógrafo", "fijo": "cabeza:Casco"})
    assert resp.status_code == 409
    clash = {"ejercito": "rojo", "fijo": ["poncho:Negro", "chaleco:Táctico"]}
    assert client.get("/aspecto", params=clash).status_code == 409


def test_every_hair_tag_the_generator_draws_has_a_godot_color(client):
    from personajes.adapters.catalog.files import FileCatalog

    catalog = FileCatalog()
    palette = {c["slug"] for c in catalog.uniforme()["pasos"]["pelo_colores"]}
    drawn = {
        slug
        for tabla in catalog.reglas()["fenotipo_ascendencias"].values()
        for slug in (tabla.get("pelo") or {})
    }
    assert drawn <= palette, drawn - palette


def test_redhead_exports_color_index_6(client):
    hoja = client.get("/plantel", params={"formato": "hoja", "ejercito": "Rojo", "semilla": 1}).json()["personajes"][0]
    hoja["tags"] = [t for t in hoja["tags"] if not t.startswith("pelo/")] + ["pelo/pelirrojo"]
    hoja["extras"] = {"semilla": "pelirrojo-1"}
    ficha = client.post("/canonizar", json=hoja).json()
    assert ficha["aspecto"]["color_pelo"] == 6
