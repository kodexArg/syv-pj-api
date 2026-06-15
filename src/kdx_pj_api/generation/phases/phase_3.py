"""Phase 3 — Attributes: fis, tac, men.

Zero randomness: a deterministic lookup on the rank's table in resources/. A
character without a known rank falls to the `ciudadano` baseline.

Vault: #syv/pj/atributos · [[atributos]] [[generacion-procedural]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder

_BASELINE = {"fis": 2, "tac": 2, "men": 2}


def run(builder: CharacterBuilder) -> None:
    if builder.rango_data and builder.rango_data.get("atributos_base"):
        builder.atributos = dict(builder.rango_data["atributos_base"])
    else:
        builder.atributos = dict(_BASELINE)
