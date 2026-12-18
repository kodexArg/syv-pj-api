"""The uniform draw honors every Cadena de Mando garment rule (syv-pj `resources/uniforme/`)."""

from __future__ import annotations

import pytest

from personajes.adapters.catalog.files import FileCatalog
from personajes.domain import uniforme
from personajes.generation.rng import PortableRng

CATALOG = FileCatalog()
RULES = CATALOG.uniforme()["pasos"]
ARMIES = CATALOG.uniforme()["ejercitos"]
POSTS = ["Soldado", *RULES["puesto_por_numero"].values()]


def _replay_ok(army: dict, post: str, sexo: str, decision: dict) -> list[str]:
    """Re-walk the steps: every chosen option must weigh > 0 given the choices before it."""
    profile = uniforme._profile(RULES, army, post)
    extra = army.get("reglas", {})
    seen = {"puesto": post, "sexo": sexo}
    errors = []
    for paso in RULES["pasos"]:
        name = paso["nombre"]
        ran = uniforme._meets(paso.get("si", {}), seen)
        if ran != (name in decision):
            errors.append(f"{name}: ran={ran}")
            continue
        if not ran:
            continue
        weights = uniforme._weights(paso, profile, seen, extra)
        value = decision[name]
        if paso.get("tipo") == "lista":
            errors += [f"{name}={v}" for v in value if weights.get(v, 0) <= 0]
        elif paso.get("tipo") != "por_puesto" and sum(weights.values()) > 0 and weights.get(value, 0) <= 0:
            errors.append(f"{name}={value}")
        seen[name] = value
    return errors


@pytest.mark.parametrize("army_name", ["Rojo", "Confederación"])
@pytest.mark.parametrize("post", POSTS)
def test_every_draw_respects_the_rules(army_name, post):
    army = ARMIES[army_name]
    for i in range(60):
        sexo = "Chica" if i % 2 else "Chico"
        decision = uniforme.decide(RULES, army, post, sexo, PortableRng(f"{army_name}:{post}:{i}"))
        assert _replay_ok(army, post, sexo, decision) == [], decision


def test_known_incompatibilities_never_happen():
    calzas = {"Calza larga", "Calza pescadora", "Minicalza"}
    for army_name, army in ARMIES.items():
        for post in POSTS:
            for i in range(80):
                d = uniforme.decide(RULES, army, post, "Chica", PortableRng(f"x:{army_name}:{post}:{i}"))
                if d["cabeza"] in {"Gorra", "Gorra blanca", "Boina", "Cofia"}:
                    assert d["pantalon"] not in calzas
                if d["pantalon"] == "Bermuda":
                    assert d["torso"] != "Camisa"
                if d["poncho"] != "Ninguno":
                    assert d["chaleco"] == "Ninguno"
                if d["mangas"] in {"Arremangada", "Larga"}:
                    assert "Reloj" not in d["accesorios"]


def test_decision_round_trips_through_tags():
    for i in range(40):
        army = ARMIES["Confederación" if i % 2 else "Rojo"]
        decision = uniforme.decide(RULES, army, POSTS[i % len(POSTS)], "Chico", PortableRng(str(i)))
        tags = uniforme.to_tags(RULES, decision)
        assert all(t.startswith("uniforme/") for t in tags)
        assert uniforme.from_tags(RULES, tags) == decision


def test_cloth_steps_are_tagged_by_name():
    decision = {"color_torso": 7, "tela": 1}
    assert uniforme.to_tags(RULES, decision) == ["uniforme/color_torso/azul_marino", "uniforme/tela/negro"]


def test_profile_post_comes_from_rank_or_specialty():
    rojo = ARMIES["Rojo"]
    assert uniforme.profile_post(["rango/lider_revolucionario"], rojo) == "Sargento"
    assert uniforme.profile_post(["rango/soldado_revolucionario", "especialidad/oficio/medico"], rojo) == "Capellán"
    assert uniforme.profile_post(["rango/piquetero"], rojo) == "Soldado"
