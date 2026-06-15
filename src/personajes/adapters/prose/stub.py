"""Lorem-ipsum prose adapter — the deferred LLM, mocked.

Implements `ProseProvider` without any model. Returns 120-200 words of lorem
ipsum, lightly anchored with the character's name and any caller `metadatos`
(e.g. a fixed origin) so the metadata path is exercised end to end. The real
Workers AI adapter will drop in beside this one (ADR-005/006).

Vault: #syv/pj/generacion · [[generacion-procedural]]
"""

from __future__ import annotations

from ...ports.prose import ProseContext

_LOREM = (
    "lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor "
    "incididunt ut labore et dolore magna aliqua ut enim ad minim veniam quis nostrud "
    "exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat duis aute "
    "irure dolor in reprehenderit in voluptate velit esse cillum dolore eu fugiat nulla "
    "pariatur excepteur sint occaecat cupidatat non proident sunt in culpa qui officia "
    "deserunt mollit anim id est laborum sed ut perspiciatis unde omnis iste natus error "
    "sit voluptatem accusantium doloremque laudantium totam rem aperiam eaque ipsa quae "
    "ab illo inventore veritatis et quasi architecto beatae vitae dicta sunt explicabo"
).split()


class StubProseProvider:
    """A `ProseProvider` that fabricates placeholder prose — no LLM involved."""

    async def write(self, context: ProseContext) -> str:
        # Total word count in [120, 200], stable per name so a fixed seed reads alike.
        target = 120 + (len(context.nombre) * 7) % 81

        lead = f"[lorem-ipsum] {context.nombre}"
        procedencia = context.metadatos.get("procedencia")
        if procedencia:
            lead += f", de {procedencia},"
        lead += " —"

        lead_words = lead.split()
        fill_needed = max(0, target - len(lead_words))
        fill = (_LOREM * (fill_needed // len(_LOREM) + 1))[:fill_needed]
        return " ".join(lead_words + fill) + "."
