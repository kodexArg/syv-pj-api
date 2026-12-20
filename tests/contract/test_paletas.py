"""Contract tests for GET /meta/uniforme/paletas (API.md §4.5) and skins in the huella."""

from __future__ import annotations

import re

from personajes.adapters.catalog.files import FileCatalog

HEX = re.compile(r"^#[0-9a-f]{6}$")
GODOT_SKINS = ["#f1d3b8", "#e0b48f", "#c68a62", "#6b4129"]  # PIELES, constantes-figura.gd


def test_palettes_are_served_from_the_ssot(client):
    resp = client.get("/meta/uniforme/paletas")
    assert resp.status_code == 200
    body = resp.json()
    assert set(body) == {"telas", "pelo_colores", "pieles"}
    for palette in body.values():
        assert [e["indice"] for e in palette] == list(range(len(palette)))
        for entry in palette:
            assert set(entry) == {"indice", "slug", "nombre", "color"} and HEX.match(entry["color"])
    assert [e["color"] for e in body["pieles"]] == GODOT_SKINS
    assert body["pelo_colores"][6] == {"indice": 6, "slug": "pelirrojo", "nombre": "Pelirrojo", "color": "#8e3b1f"}
    assert len(body["telas"]) == 9 and body["telas"][0]["slug"] == "verde_oliva"


def test_every_skin_tag_maps_to_a_served_skin(client):
    catalog = FileCatalog()
    served = {e["indice"] for e in client.get("/meta/uniforme/paletas").json()["pieles"]}
    assert set(catalog.reglas()["cadena_de_mando"]["piel_tono"].values()) <= served


def test_skins_change_the_rules_digest(tmp_path):
    import shutil

    src = FileCatalog().base
    copy = tmp_path / "resources"
    shutil.copytree(src, copy)
    pasos = copy / "uniforme" / "pasos.md"
    pasos.write_text(pasos.read_text().replace("#f1d3b8", "#f1d3b9"))
    assert FileCatalog(copy).rules_digest() != FileCatalog(src).rules_digest()


def test_legacy_skins_still_map_to_a_tone():
    tabla = FileCatalog().reglas()["cadena_de_mando"]["piel_tono"]
    assert (tabla["triguena"], tabla["oscura"], tabla["muy_oscura"]) == (2, 3, 3)
