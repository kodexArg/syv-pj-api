"""Contract tests for GET /plantel (API.md §2.1) — the Cadena de Mando roster in Godot's schema."""

from __future__ import annotations

TOP_KEYS = {"semilla", "identidad", "cuerpo", "piel", "rostro", "pelo", "uniforme", "huella"}
CABEZA = {"Nada", "Casco", "Casco médico frontal", "Casco médico lateral", "Gorra", "Gorra blanca", "Boina", "Cofia"}
TORSO = {"Remera", "Musculosa", "Top", "Camisa", "Polera", "Clerical", "Marinera"}


def test_plantel_without_ejercito_returns_32_numbered_characters(client):
    resp = client.get("/plantel", params={"semilla": 12345})
    assert resp.status_code == 200
    body = resp.json()
    assert (body["version"], body["contrato"]) == (1, "barraca_syv_pj")
    plantel = body["personajes"]
    assert [p["identidad"]["numero"] for p in plantel] == list(range(1, 33))
    assert {p["identidad"]["ejercito"] for p in plantel[:16]} == {"Rojo"}
    assert {p["identidad"]["ejercito"] for p in plantel[16:]} == {"Confederación"}
    for p in plantel:
        assert set(p) == TOP_KEYS
        assert isinstance(p["semilla"], int)
        assert p["rostro"] == "Del modelo"


def test_plantel_one_army_numbers_posts_1_to_16(client):
    plantel = client.get("/plantel", params={"ejercito": "Confederación", "semilla": 7}).json()["personajes"]
    assert len(plantel) == 16
    assert [p["identidad"]["numero"] for p in plantel] == list(range(17, 33))
    assert [p["identidad"]["puesto"] for p in plantel] == list(range(1, 17))
    sargento = plantel[0]
    assert sargento["identidad"]["nombre"] == "Sargento"
    assert sargento["uniforme"]["cabeza"] in {"Boina", "Gorra"}  # Confederación sergeant profile
    assert sargento["uniforme"]["torso"] == "Camisa"
    assert sargento["uniforme"]["hombros"] == "Sargento"
    assert sargento["identidad"]["slug"] is None


def test_plantel_rojo_leader_wears_red_beret_and_poncho(client):
    plantel = client.get("/plantel", params={"ejercito": "Rojo", "semilla": 7}).json()["personajes"]
    assert [p["identidad"]["numero"] for p in plantel] == list(range(1, 17))
    assert plantel[0]["identidad"]["nombre"] == "Líder Revolucionario"
    uniforme = plantel[0]["uniforme"]
    assert (uniforme["cabeza"], uniforme["cabeza_variante"]) == ("Boina", "Boina roja")
    assert uniforme["poncho"] == "Rojo bordes negros"
    assert uniforme["chaleco"] == "Ninguno"


def test_plantel_values_stay_inside_godot_vocabulary(client):
    for p in client.get("/plantel", params={"semilla": 99}).json()["personajes"]:
        assert (p["cuerpo"]["sexo"], p["cuerpo"]["plantilla"]) in {("Chica", "eva"), ("Chico", "peron")}
        assert 0 <= p["piel"]["tono"] <= 3
        if "color" in p["pelo"]:
            assert p["pelo"]["color"] in {0, 1, 2, 3, 4, 6}
        if "cabeza" in p["uniforme"]:
            assert p["uniforme"]["cabeza"] in CABEZA
        if "torso" in p["uniforme"]:
            assert p["uniforme"]["torso"] in TORSO


def test_plantel_is_reproducible_by_semilla(client):
    a = client.get("/plantel", params={"semilla": 4242}).json()["personajes"]
    b = client.get("/plantel", params={"semilla": 4242}).json()["personajes"]
    c = client.get("/plantel", params={"semilla": 4243}).json()["personajes"]
    assert a == b
    assert a != c


def test_plantel_character_seed_matches_the_army_subset(client):
    full = client.get("/plantel", params={"semilla": 5}).json()["personajes"]
    rojo = client.get("/plantel", params={"ejercito": "Rojo", "semilla": 5}).json()["personajes"]
    assert full[:16] == rojo


def test_plantel_unknown_ejercito_is_404(client):
    assert client.get("/plantel", params={"ejercito": "Iglesia"}).status_code == 404


def test_plantel_facial_hair_travels_in_pelo_and_only_for_chico(client):
    chicos = chicas = 0
    for semilla in range(1, 6):
        for p in client.get("/plantel", params={"semilla": semilla}).json()["personajes"]:
            assert "barba" not in p["uniforme"] and "bigote" not in p["uniforme"]
            if p["cuerpo"]["sexo"] == "Chico":
                chicos += 1
                assert p["pelo"]["barba"] in {"Ninguna", "Suave", "Completa", "Candado suave", "Larga"}
                assert p["pelo"]["bigote"] in {"No", "Sí", "Tupido"}
            else:
                chicas += 1
                assert "barba" not in p["pelo"] and "bigote" not in p["pelo"]
    assert chicos and chicas
