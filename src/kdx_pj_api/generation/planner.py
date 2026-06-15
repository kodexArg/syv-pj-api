"""Planner — resolves each generation parameter *before* the phases run.

Design patterns:

- **Strategy** — every parameter can be filled by one of several interchangeable
  policies: an explicit *parameter* (override), a *stochastic* draw (uniform), a
  *probabilistic* draw (weighted), or a fixed *default*. Each policy lives behind
  a common call shape, so swapping one for another never ripples outward.
- **Open/Closed** — the planner core is closed for modification: adding a new
  parameter (subfacción, rango, mando, rol…) means *registering* one more resolver
  in `RESOLVERS`, never editing `plan()`. New strategies plug in the same way.

YAGNI for now: the generator already accepts `{clave: valor}` parameters that
override defaults, but only `faccion` is wired — and only with its stochastic
(uniform-random) strategy. Everything else is still produced by the legacy phases
until it is migrated here, one parameter at a time.

The priority order mirrors affiliation: facción → subfacción → rango → mando → rol.

Vault: #syv/pj/procedural · [[generacion-procedural]]
"""

from __future__ import annotations

from typing import Callable

from .builder import CharacterBuilder
from .phases import (
    edad,
    faccion,
    genero,
    mando,
    nombre,
    rango,
    rol_operativo,
    sobrenombre,
    subfaccion,
)

# A resolver writes one parameter into the builder, honoring `parametros` overrides.
Resolver = Callable[[CharacterBuilder, dict], None]

# Ordered registry (priority = order). Add a parameter here, never inside plan().
# Order matters: later resolvers read what earlier ones fixed (a name needs the
# gender; an age needs the rank's range). Covers phase 1 (affiliation) + phase 2
# (identity).
RESOLVERS: list[tuple[str, Resolver]] = [
    # 🏴 Phase 1 — affiliation
    (faccion.CLAVE, faccion.resolver),              # 🚩 facción
    (subfaccion.CLAVE, subfaccion.resolver),        # 🎗️ subfacción
    (rango.CLAVE, rango.resolver),                  # 🎖️ rango
    (mando.CLAVE, mando.resolver),                  # 👑 mando
    (rol_operativo.CLAVE, rol_operativo.resolver),  # 🎯 rol operativo
    # 🪪 Phase 2 — identity
    (genero.CLAVE, genero.resolver),                # ⚧ género
    (edad.CLAVE, edad.resolver),                    # 🎂 edad
    (nombre.CLAVE, nombre.resolver),                # ✍️ nombre
    (sobrenombre.CLAVE, sobrenombre.resolver),      # 🏷️ sobrenombre
]


class Planner:
    """Drives the registered resolvers over a builder, in priority order."""

    def plan(self, builder: CharacterBuilder, parametros: dict) -> None:
        for _clave, resolver in RESOLVERS:
            resolver(builder, parametros)
