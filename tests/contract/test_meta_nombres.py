"""Contract tests: names in palettes, /meta/ascendencia and /meta/especialidad (API.md §4.5–§4.7)."""

from __future__ import annotations


def test_every_palette_entry_has_a_name(client):
    body = client.get("/meta/uniforme/paletas").json()
    for palette in body.values():
        for entry in palette:
            assert set(entry) == {"indice", "slug", "nombre", "color"} and entry["nombre"]
    assert body["pelo_colores"][6]["nombre"] == "Pelirrojo"


def test_ancestries_are_served_with_name_and_tag(client):
    body = client.get("/meta/ascendencia").json()
    assert [a["slug"] for a in body] == ["caucasica", "latina", "negra"]
    assert body[0] == {"slug": "caucasica", "nombre": "Caucásica", "tags": ["ascendencia/caucasica"]}


def test_specialties_are_served_from_every_pool(client):
    body = client.get("/meta/especialidad").json()
    assert len(body) > 100
    for entry in body:
        assert entry["nombre"] and any(t.startswith("pool/") for t in entry["tags"])
        # Served as the files say: each pool has one «no specialty» entry, the rest are
        # `especialidad/<sub>/<x>` (some upstream tags still spell the slug with hyphens).
        assert entry["slug"] == "sin_especialidad" or entry["slug"].startswith("especialidad/")
    pools = {t for e in body for t in e["tags"] if t.startswith("pool/")}
    assert {"pool/fuerzas_armadas", "pool/ejercito_rojo"} <= pools


def test_specialty_subcategory_filter(client):
    combate = client.get("/meta/especialidad/combate").json()
    assert combate and all("especialidad/combate" in e["tags"] for e in combate)
