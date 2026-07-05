"""FUTURE: Workers AI adapter for `ImagePromptProvider` — not implemented yet.

Anticipated binding: `env.AI` (Cloudflare Workers AI, ADR-005), the same seam the
future prose Workers AI adapter will use. Out of scope for this step (Frente B of
the api-plan): no `env.AI` binding is registered in `wrangler.jsonc`, and this
class is not wired into `api/deps.py`. It exists only to reserve the shape.

"""

from __future__ import annotations

from ...ports.image_prompt import ImagePromptContext, ImagePromptSections


class WorkersAIImagePromptProvider:
    """FUTURE: an `ImagePromptProvider` backed by Cloudflare Workers AI (`env.AI`)."""

    async def write(self, context: ImagePromptContext) -> ImagePromptSections:
        raise NotImplementedError(
            "WorkersAIImagePromptProvider is a FUTURE adapter; not implemented."
        )
