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


class Incompatible(Exception):
    """A fixed piece is not allowed by the rules given the rest of the draw."""


def _allowed(paso: dict, weights: dict, value: object) -> bool:
    if weights.get(value, 0) > 0:
        return True
    # All-zero steps fall back to the first option with a piece; that one is allowed.
    return sum(weights.values()) <= 0 and value == _pick(_NoRng(), paso, weights)


class _NoRng:
    def random(self) -> float:
        return 0.0


def decide(
    rules: dict, army: dict | None, post: str, sexo: str | None, rng: _Rng, fixed: dict | None = None
) -> dict:
    """Walk the steps in order and return `{paso: valor}` (lists for `lista` steps).

    `army` is the army profile (`rojo`/`confederacion`), or None for the generic posts.
    `sexo` is Godot's `Chica`/`Chico` (or None), fixed by the sheet's phenotype.
    `fixed` pins `{paso: valor}`; a pinned value the rules forbid here raises `Incompatible`
    (callers retry with another seed: earlier draws may be what forbids it).
    """
    fixed = fixed or {}
    profile = _profile(rules, army, post)
    extra = (army or {}).get("reglas", {})
    decision: dict = {"puesto": post}
    if sexo:
        decision["sexo"] = sexo
    for paso in rules["pasos"]:
        name = paso["nombre"]
        if not _meets(paso.get("si", {}), decision):
            if name in fixed:
                raise Incompatible(f"{name} no corre con lo demás fijado")
            continue
        kind = paso.get("tipo", "opciones")
        if kind == "por_puesto":
            decision[name] = rules["insignia_por_puesto"].get(post, paso["defecto"])
            if name in fixed and fixed[name] != decision[name]:
                raise Incompatible(f"{name} sale del puesto: {decision[name]}")
            continue
        weights = _weights(paso, profile, decision, extra)
        if name in fixed:
            pinned = fixed[name] if kind == "lista" else [fixed[name]]
            pinned = pinned if isinstance(pinned, list) else [pinned]
            if not all(_allowed(paso, weights, v) for v in pinned):
                raise Incompatible(f"{name}: {fixed[name]} no es compatible")
            decision[name] = list(pinned) if kind == "lista" else pinned[0]
        elif kind == "lista":
            decision[name] = _pick_list(rng, weights)
        else:
            decision[name] = _pick(rng, paso, weights)
    decision.pop("puesto")
    decision.pop("sexo", None)
    return decision


def parse_fixed(rules: dict, pairs: list[tuple[str, str]]) -> dict:
    """`[(paso, texto)]` -> `{paso: valor de Godot}`; texto is the Godot value or its slug.

    Raises KeyError naming the bad step or value.
    """
    steps = {p["nombre"]: p for p in rules["pasos"]}
    out: dict = {}
    for name, text in pairs:
        if name not in steps:
            raise KeyError(f"paso desconocido: {name}")
        lookup = {_slug(rules, name, v): v for v in _values(rules, steps[name])}
        key = text if text in lookup else slugify(text)
        if name in _INDEXED and text.isdigit():
            key = _slug(rules, name, int(text)) if int(text) < len(rules["telas"]) else text
        if key not in lookup:
            raise KeyError(f"valor desconocido para {name}: {text}")
        value = lookup[key]
        if steps[name].get("tipo") == "lista":
            out.setdefault(name, []).append(value)
        else:
            out[name] = value
    return out


_BARE = {"barba": "Ninguna", "bigote": "No"}


def apply_vello(decision: dict, army: dict | None, sexo: str | None, rng: _Rng) -> dict:
    """Women's facial hair (`vello_chica` of the army profile), drawn with its own rng.

    The general beard/moustache steps only run for `Chico`; an army with `vello_chica`
    gives women a small chance of each. A bare result adds nothing, so a woman without
    facial hair keeps exactly the decision she had. Returns `decision` (updated in place).
    """
    if sexo != "Chica" or not army or not army.get("vello_chica"):
        return decision
    for paso, weights in army["vello_chica"].items():
        value = _pick(rng, {"nombre": paso}, weights)
        if value != _BARE.get(paso):
            decision[paso] = value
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
