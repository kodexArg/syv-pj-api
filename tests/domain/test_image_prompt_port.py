"""The stub adapter must satisfy the `ImagePromptProvider` protocol structurally."""

from __future__ import annotations

from personajes.adapters.image_prompt.stub import StubImagePromptProvider
from personajes.ports.image_prompt import ImagePromptProvider


def test_stub_satisfies_protocol():
    provider = StubImagePromptProvider()
    assert isinstance(provider, ImagePromptProvider)
