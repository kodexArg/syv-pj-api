"""Contract tests for washed hair (fenotipo_pelo): natural tones, fit for the skin, beard alike."""

from __future__ import annotations

import pytest

from personajes.adapters.catalog.files import FileCatalog

PELO = FileCatalog().reglas()["fenotipo_pelo"]
CANOSO = 5


def _fenotipo(body: dict) -> dict[str, str]:
    return {t.split("/")[0]: t.split("/")[1] for t in body["tags"] if t.split("/")[0] in ("ascendencia", "piel", "pelo")}


@pytest.mark.parametrize("pelo", ["canoso", "azul", "verde", "violeta"])
def test_a_dye_or_grey_cannot_be_pinned(client, pelo):
    resp = client.get("/generar", params={"faccion": "fuerzas_armadas", "tag": f"pelo/{pelo}"})
    assert resp.status_code == 409


@pytest.mark.parametrize("piel", ["oliva", "morena"])
def test_blond_or_red_with_dark_skin_is_impossible(client, piel):
    for pelo in ("rubio", "pelirrojo"):
        resp = client.get("/generar", params={"faccion": "ejercito_rojo", "tag": [f"piel/{piel}", f"pelo/{pelo}"]})
        assert resp.status_code == 409


def test_pinned_blond_draws_a_fair_skin(client):
    for i in range(20):
        body = client.get("/generar", params={"faccion": "ejercito_rojo", "semilla": f"rubio-{i}", "tag": "pelo/rubio"}).json()
        fenotipo = _fenotipo(body)
        assert fenotipo["pelo"] == "rubio"
        assert fenotipo["piel"] in {"muy_clara", "clara"}
        assert [t for t in body["tags"] if t.startswith("pelo/")] == ["pelo/rubio"]


def test_pinned_skin_draws_a_hair_that_fits_it(client):
    for i in range(20):
        body = client.get("/generar", params={"faccion": "fuerzas_armadas", "semilla": f"morena-{i}", "tag": "piel/morena"}).json()
        fenotipo = _fenotipo(body)
        assert fenotipo["piel"] == "morena"
        assert PELO["morena"].get(fenotipo["pelo"], 0) > 0


def test_pinned_ancestry_outside_its_skins_is_409(client):
    resp = client.get("/generar", params={"faccion": "fuerzas_armadas", "tag": ["ascendencia/negra", "piel/muy_clara"]})
    assert resp.status_code == 409


def test_drawn_hair_is_always_washed_and_fits_the_skin(client):
    for i in range(30):
        for faccion in ("fuerzas_armadas", "ejercito_rojo"):
            fenotipo = _fenotipo(client.get("/generar", params={"faccion": faccion, "semilla": f"lavado-{i}"}).json())
            assert PELO[fenotipo["piel"]].get(fenotipo["pelo"], 0) > 0


def test_roster_hair_is_natural_and_beard_has_no_colour_of_its_own(client):
    for semilla in (1, 2, 3):
        for p in client.get("/plantel", params={"semilla": semilla}).json()["personajes"]:
            assert p["pelo"]["color"] != CANOSO
            assert set(p["pelo"]) <= {"color", "peinado", "barba", "bigote"}
            assert not {"color_barba", "color_bigote"} & set(p["uniforme"])
