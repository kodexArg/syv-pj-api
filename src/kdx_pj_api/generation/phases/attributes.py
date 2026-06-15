"""Phase 3 — Attributes: fis, tac, men.

Zero randomness: a deterministic lookup on the rank's table in resources/. A
character without a known rank falls to the `ciudadano` baseline.

Vault: #syv/pj/atributos · [[atributos]] [[generacion-procedural]]
"""

from __future__ import annotations

from ..state import GenState

_BASELINE = {"fis": 2, "tac": 2, "men": 2}


def run(state: GenState) -> None:
    if state.rango_data and state.rango_data.get("atributos_base"):
        state.atributos = dict(state.rango_data["atributos_base"])
    else:
        state.atributos = dict(_BASELINE)
