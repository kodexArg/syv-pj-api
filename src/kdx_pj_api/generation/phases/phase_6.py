"""Phase 6 — Bonds: lealtad.*, aliado.*, nemesis.*.

Pure procedural generation seeds only the base loyalty to one's own faction —
the floor of subordination. Allies and nemeses are earned in campaign, not at
birth, so none are drawn here.

Vault: #syv/pj/generacion #syv/pj/vinculos · [[generacion-procedural]] [[lealtad]] [[nemesis-y-aliados]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder


def run(builder: CharacterBuilder) -> None:
    # 6.1 Base loyalty to the faction (deterministic).
    if builder.faccion:
        builder.tags.append(f"lealtad.{builder.faccion}")

    # 6.2 Allies / nemeses are campaign-earned: none in pure generation.
