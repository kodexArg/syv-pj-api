"""Renamed posts and ranks keep their slugs (syv-pj 723180c): only display names change."""

from __future__ import annotations


def test_squad_templates_use_the_new_post_names(client):
    escuadras = {e["slug"]: e for e in client.get("/meta/escuadra").json()}
    fa = {p["orden"]: p for p in escuadras["fuerzas_armadas"]["puestos"]}
    rojo = {p["orden"]: p for p in escuadras["ejercito_rojo"]["puestos"]}
    assert fa[8]["nombre"] == "Fusilero" and fa[8]["rango"] == "soldado_linea"
    assert rojo[12]["nombre"] == "Patriota" and rojo[12]["rango"] == "piquetero"


def test_rank_piquetero_is_named_patriota(client):
    rangos = {(r["faccion"], r["slug"]): r for r in client.get("/meta/rangos").json()}
    assert rangos[("ejercito_rojo", "piquetero")]["nombre"] == "Patriota"


def test_roster_shows_the_new_names(client):
    plantel = client.get("/plantel", params={"semilla": 1}).json()["personajes"]
    nombres = {p["identidad"]["numero"]: p["identidad"]["nombre"] for p in plantel}
    assert nombres[12] == "Patriota" and nombres[24] == "Fusilero"
