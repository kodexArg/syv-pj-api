"""The stub adapter must satisfy the `ImagePromptProvider` protocol structurally."""

from __future__ import annotations

import pytest

from personajes.adapters.image_prompt.stub import StubImagePromptProvider
from personajes.ports.image_prompt import ImagePromptProvider, ImagePromptSections


def test_stub_satisfies_protocol():
    provider = StubImagePromptProvider()
    assert isinstance(provider, ImagePromptProvider)


def test_sections_reject_combined_word_budget_overflow():
    """The ~450-600 token budget is a port invariant, not just a stub property:
    any provider (stub, future LLM adapter) must produce sections that fit."""
    over_budget = " ".join(["palabra"] * 500)
    with pytest.raises(ValueError):
        ImagePromptSections(
            presentacion=over_budget, loras="ok", vestimenta="ok"
        )


def test_sections_within_budget_construct_fine():
    ImagePromptSections(
        presentacion="una presentacion breve",
        loras="sin referencias",
        vestimenta="vestimenta sobria",
    )
