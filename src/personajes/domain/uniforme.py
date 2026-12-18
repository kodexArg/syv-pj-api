"""Cadena de Mando uniform draw — a port of the game's `decidir.gd` over `resources/uniforme/`.

The rules (steps, army profiles, garment compatibility) are the syv-pj SSOT; the game
generates its GDScript from the same YAML, so both draw under identical rules. Draws
are not bit-identical across engines (different RNGs) — the API exports the whole
decision so the game applies it instead of re-drawing.

A decision is stored on the sheet as tags `uniforme/<paso>/<slug>` and read back with
`from_tags`, so a canonized sheet exports the same uniform forever.

"""

from __future__ import annotations

import re
import unicodedata
from typing import Protocol

CATEGORY = "uniforme"
_INDEXED = {"tela", "color_torso", "color_chaleco"}  # Godot cloth indices, named by `telas`


class _Rng(Protocol):
    def random(self) -> float: ...


def slugify(value: object) -> str:
    text = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def profile_post(tags: list[str], army: dict) -> str:
    """The Godot post whose uniform this sheet wears: first `perfil` tag it carries."""
    owned = set(tags)
    for entry in army.get("perfil", []):
        if entry["tag"] in owned:
            return entry["puesto"]
    return "Soldado"


def _meets(si: dict, decision: dict) -> bool:
    for paso, allowed in si.items():
        if paso not in decision:
            return False
        chosen = decision[paso]
        values = chosen if isinstance(chosen, list) else [chosen]
        if not any(v in allowed for v in values):
            return False
    return True


def _profile(rules: dict, army: dict | None, post: str) -> dict:
    if army is None:
        generic = rules["puestos_genericos"]
        return generic.get(post, generic["Soldado"])
    profile = dict(army.get("base", {}))
    profile.update(army.get("puestos", {}).get(post, {}))
    return profile


def _weights(paso: dict, profile: dict, decision: dict, extra: dict) -> dict:
    weights = dict(paso.get("opciones", {}))
    name = paso["nombre"]
    if name in profile:
        weights = {opt: profile[name].get(opt, 0) for opt in weights}
    for regla in paso.get("reglas", []) + extra.get(name, []):
        if not _meets(regla.get("si", {}), decision):
            continue
        for opt, w in regla.get("pesos", {}).items():
            weights[opt] = w
        for opt in regla.get("prohibe", []):
            weights[opt] = 0
        if "solo" in regla:
            for opt in weights:
                if opt not in regla["solo"]:
                    weights[opt] = 0
    return weights


def _pick(rng: _Rng, paso: dict, weights: dict) -> object:
    total = float(sum(weights.values()))
    roll = rng.random() * total
    if total <= 0:
        sin_pieza = paso.get("sin_pieza", [])
        return next((opt for opt in weights if opt not in sin_pieza), next(iter(weights)))
    last = None
    for opt, w in weights.items():
        if w <= 0:
            continue
        last = opt
        roll -= w
        if roll < 0:
            return opt
    return last


def _pick_list(rng: _Rng, weights: dict) -> list:
    return [opt for opt, w in weights.items() if rng.random() * 100.0 < w]


def decide(rules: dict, army: dict | None, post: str, sexo: str | None, rng: _Rng) -> dict:
    """Walk the steps in order and return `{paso: valor}` (lists for `lista` steps).

    `army` is the army profile (`rojo`/`confederacion`), or None for the generic posts.
    `sexo` is Godot's `Chica`/`Chico` (or None), fixed by the sheet's phenotype.
    """
    profile = _profile(rules, army, post)
    extra = (army or {}).get("reglas", {})
    decision: dict = {"puesto": post}
    if sexo:
        decision["sexo"] = sexo
    for paso in rules["pasos"]:
        if not _meets(paso.get("si", {}), decision):
            continue
        name = paso["nombre"]
        kind = paso.get("tipo", "opciones")
        if kind == "por_puesto":
            decision[name] = rules["insignia_por_puesto"].get(post, paso["defecto"])
        elif kind == "lista":
            decision[name] = _pick_list(rng, _weights(paso, profile, decision, extra))
        else:
            decision[name] = _pick(rng, paso, _weights(paso, profile, decision, extra))
    decision.pop("puesto")
    decision.pop("sexo", None)
    return decision


def _slug(rules: dict, paso: str, value: object) -> str:
    if paso in _INDEXED:
        return rules["telas"][int(value)]["slug"]
    return slugify(value)


def to_tags(rules: dict, decision: dict) -> list[str]:
    tags = []
    for paso, value in decision.items():
        for v in value if isinstance(value, list) else [value]:
            tags.append(f"{CATEGORY}/{paso}/{_slug(rules, paso, v)}")
    return tags


def _values(rules: dict, paso: dict) -> list:
    values = list(paso.get("opciones", {}))
    if paso.get("tipo") == "por_puesto":
        values = list(dict.fromkeys([*rules["insignia_por_puesto"].values(), paso["defecto"]]))
    return values


def from_tags(rules: dict, tags: list[str]) -> dict:
    """Rebuild the decision (Godot values, step order) from `uniforme/<paso>/<slug>` tags."""
    by_step: dict[str, list[str]] = {}
    for tag in tags:
        parts = tag.split("/")
        if len(parts) == 3 and parts[0] == CATEGORY:
            by_step.setdefault(parts[1], []).append(parts[2])
    decision: dict = {}
    for paso in rules["pasos"]:
        name = paso["nombre"]
        if name not in by_step:
            # An unconditional list step that drew nothing leaves no tag: it is `[]`.
            if by_step and paso.get("tipo") == "lista" and not paso.get("si"):
                decision[name] = []
            continue
        lookup = {_slug(rules, name, v): v for v in _values(rules, paso)}
        found = [lookup[s] for s in by_step[name] if s in lookup]
        if paso.get("tipo") == "lista":
            decision[name] = found
        elif found:
            decision[name] = found[-1]
    return decision


def is_uniform_tag(tag: str) -> bool:
    return tag.startswith(CATEGORY + "/")
