"""Gabriel's beard, moustache and red-hair rules per army (syv-pj `resources/uniforme/`, `fenotipo_pelo_por_faccion`)."""

from __future__ import annotations

from collections import Counter

from personajes.adapters.catalog.files import FileCatalog
from personajes.domain import uniforme
from personajes.generation.rng import PortableRng

CATALOG = FileCatalog()
RULES = CATALOG.uniforme()["pasos"]
ARMIES = CATALOG.uniforme()["ejercitos"]
SEEDS = range(1, 41)


def _hojas(client, ejercito):
    for s in SEEDS:
        yield from client.get("/plantel", params={"formato": "hoja", "ejercito": ejercito, "semilla": s}).json()["personajes"]


def _puesto(hoja) -> int:
    return int(next(t for t in hoja["tags"] if t.startswith("cadena_de_mando/")).split("/")[1])


def test_confederacion_men_wear_no_beard_but_the_chaplain(client):
    for hoja in _hojas(client, "Confederación"):
        a = hoja["aspecto"]
        if a["sexo"] == "Chico" and _puesto(hoja) != 22:  # 22 = Capellán (puesto 6)
            assert a["barba"] == "Ninguna", hoja["identidad"]


def test_confederacion_chaplain_beards_more_than_the_average():
    con_barba = sum(
        uniforme.decide(RULES, ARMIES["Confederación"], "Capellán", "Chico", PortableRng(f"cap:{i}"))["barba"] != "Ninguna"
        for i in range(400)
    )
    assert con_barba / 400 > 0.80  # the even step gives 75 %


def test_confederacion_women_never_beard_nor_moustache(client):
    for hoja in _hojas(client, "Confederación"):
        if hoja["aspecto"]["sexo"] == "Chica":
            assert not {"barba", "bigote"} & set(hoja["aspecto"])


def test_rojo_leader_always_long_beard_thick_moustache_and_very_long_hair(client):
    for hoja in _hojas(client, "Rojo"):
        if _puesto(hoja) == 1:
            a = hoja["aspecto"]
            assert a["peinado"] == "Muy largo"
            if a["sexo"] == "Chico":
                assert (a["barba"], a["bigote"]) == ("Larga", "Tupido")


def test_new_pieces_never_appear_outside_their_rules(client):
    for ejercito in ("Rojo", "Confederación"):
        for hoja in _hojas(client, ejercito):
            a = hoja["aspecto"]
            if _puesto(hoja) != 1:
                assert a.get("barba") != "Larga" and a.get("bigote") != "Tupido"


def test_rojo_women_beard_and_moustache_at_one_percent():
    rojo = ARMIES["Rojo"]
    barba = bigote = 0
    n = 20000
    for i in range(n):
        d = uniforme.apply_vello({}, rojo, "Chica", PortableRng(f"v:{i}"))
        barba += "barba" in d
        bigote += "bigote" in d
    assert 0.007 < barba / n < 0.013 and 0.007 < bigote / n < 0.013
    assert uniforme.apply_vello({}, ARMIES["Confederación"], "Chica", PortableRng("x")) == {}
    assert uniforme.apply_vello({}, rojo, "Chico", PortableRng("x")) == {}


def test_confederacion_has_more_redheads_and_hair_stays_washed(client):
    conf, rojo = Counter(), Counter()
    for counter, ejercito in ((conf, "Confederación"), (rojo, "Rojo")):
        for hoja in _hojas(client, ejercito):
            piel = next(t for t in hoja["tags"] if t.startswith("piel/"))
            pelo = next(t for t in hoja["tags"] if t.startswith("pelo/"))
            if pelo == "pelo/pelirrojo":
                assert piel in ("piel/clara", "piel/muy_clara")
            counter[pelo] += 1
    assert conf["pelo/pelirrojo"] / sum(conf.values()) > 2 * rojo["pelo/pelirrojo"] / sum(rojo.values())


def test_pinned_redhead_needs_a_light_skin_in_confederacion(client):
    ok = client.get("/generar", params={"faccion": "fuerzas_armadas", "tag": ["pelo/pelirrojo", "piel/muy_clara"]})
    assert ok.status_code == 200
    bad = client.get("/generar", params={"faccion": "fuerzas_armadas", "tag": ["pelo/pelirrojo", "piel/morena"]})
    assert bad.status_code == 409
