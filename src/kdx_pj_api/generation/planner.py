"""Planner — the procedural generation engine: runs every phase and threads a
functional **handoff** from one phase to the next.

Design patterns:

- **Pipeline / functional handoff** — `plan()` folds the phases in order; each
  phase receives the previous phase's output as a plain `dict` (`anterior`, taken
  from `builder.snapshot()`) and hands its own snapshot forward. The phase order
  lives **here and nowhere else** (this engine absorbed the old `pipeline`
  Director, which is now a thin composition root).
- **Strategy** — each parameter is filled by one interchangeable policy
  (from-parameter / probabilistic / stochastic / default) behind a common resolver
  shape `resolver(builder, parametros, anterior)`.
- **Open/Closed** — adding a parameter means registering one resolver inside a
  phase of `PHASES`; `plan()` never changes.

Async: the only `await` is the prose phase — the single I/O boundary (ADR-006);
every other phase is synchronous. The legacy `phase_3..7` modules still run here
(mutating the builder directly) until each is disarmed into resolvers; they will
become `PHASES` entries one by one.

Vault: #syv/pj/procedural · [[generacion-procedural]]
"""

from __future__ import annotations

from typing import Callable

from ..ports.prose import ProseProvider
from .builder import CharacterBuilder
from .phases import (
    edad,
    faccion,
    genero,
    mando,
    nombre,
    phase_3,
    phase_4,
    phase_5,
    phase_6,
    phase_7,
    phase_8,
    rango,
    rol_operativo,
    sobrenombre,
    subfaccion,
)

# A resolver fills one parameter into the builder, given the previous phase's
# handoff (`anterior`) and the caller's overrides (`parametros`).
Resolver = Callable[[CharacterBuilder, dict, dict], None]

# Sync phases already disarmed into functional resolvers, grouped by phase. Every
# resolver of a phase receives the SAME `anterior` = the prior phase's handoff.
PHASES: list[tuple[str, list[Resolver]]] = [
    ("afiliacion", [                              # 🏴 phase 1
        faccion.resolver,                         # 🚩 facción
        subfaccion.resolver,                      # 🎗️ subfacción
        rango.resolver,                           # 🎖️ rango
        mando.resolver,                           # 👑 mando
        rol_operativo.resolver,                   # 🎯 rol operativo
    ]),
    ("identidad", [                               # 🪪 phase 2
        genero.resolver,                          # ⚧ género
        edad.resolver,                            # 🎂 edad
        nombre.resolver,                          # ✍️ nombre
        sobrenombre.resolver,                     # 🏷️ sobrenombre
    ]),
]

# Legacy sync phases not yet disarmed into resolvers (transitional). They mutate
# the builder directly; they migrate into PHASES one at a time.
_LEGACY = [phase_3.run, phase_4.run, phase_5.run, phase_6.run, phase_7.run]


class Planner:
    """Runs all phases over a builder, threading a dict handoff; awaits prose."""

    async def plan(
        self, builder: CharacterBuilder, parametros: dict, prose: ProseProvider
    ) -> dict:
        anterior: dict = {}
        for _fase, resolvers in PHASES:
            for resolver in resolvers:
                resolver(builder, parametros, anterior)
            anterior = builder.snapshot()         # handoff to the next phase

        for run in _LEGACY:                       # transitional sync phases (3-7)
            run(builder)
        anterior = builder.snapshot()

        await phase_8.run(builder, prose)         # 📜 phase 8 — the one async seam
        return builder.snapshot()
