"""Phase 6 — Bonds: lealtad.*, aliado.*, nemesis.*.

Pure procedural generation seeds only the base loyalty to one's own faction —
the floor of subordination. Allies and nemeses are earned in campaign, not at
birth, so none are drawn here.

Vault: #syv/pj/generacion #syv/pj/vinculos · [[generacion-procedural]] [[lealtad]] [[nemesis-y-aliados]]
"""

from __future__ import annotations

from ..state import GenState


def run(state: GenState) -> None:
    # 6.1 Base loyalty to the faction (deterministic).
    if state.faccion:
        state.tags.append(f"lealtad.{state.faccion}")

    # 6.2 Allies / nemeses are campaign-earned: none in pure generation.
