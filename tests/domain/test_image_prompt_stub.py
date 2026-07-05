"""TDD for `StubImagePromptProvider` — deterministic, capped, non-LLM prose."""

from __future__ import annotations

import asyncio

import pytest

from personajes.adapters.image_prompt.stub import StubImagePromptProvider
from personajes.ports.image_prompt import WORD_BUDGET, ImagePromptContext


def _context(**overrides) -> ImagePromptContext:
    defaults = dict(
        nombre="Damian Diconte",
        genero="masculino",
        edad=34,
        faccion="Sagrada Inquisicion Argentina",
        rango="Inquisidor",
        tags=["aspecto.tirador", "aspecto.veterano"],
        lora_triggers=["trg_tirador_01", "trg_veterano_02"],
        metadatos={},
    )
    defaults.update(overrides)
    return ImagePromptContext(**defaults)


def test_deterministic_output():
    provider = StubImagePromptProvider()
    context = _context()
    first = asyncio.run(provider.write(context))
    second = asyncio.run(provider.write(context))
    assert first == second


def test_three_sections_nonempty():
    provider = StubImagePromptProvider()
    sections = asyncio.run(provider.write(_context()))
    assert sections.presentacion.strip()
    assert sections.loras.strip()
    assert sections.vestimenta.strip()


def test_respects_token_budget():
    provider = StubImagePromptProvider()
    sections = asyncio.run(provider.write(_context()))
    total_words = (
        len(sections.presentacion.split())
        + len(sections.loras.split())
        + len(sections.vestimenta.split())
    )
    assert total_words <= WORD_BUDGET


def test_loras_section_mentions_triggers():
    provider = StubImagePromptProvider()
    context = _context(lora_triggers=["trg_alpha", "trg_beta"])
    sections = asyncio.run(provider.write(context))
    assert "trg_alpha" in sections.loras
    assert "trg_beta" in sections.loras


def test_different_context_can_differ():
    provider = StubImagePromptProvider()
    sections_a = asyncio.run(provider.write(_context(nombre="Ana")))
    sections_b = asyncio.run(provider.write(_context(nombre="Beltran")))
    assert sections_a.presentacion != sections_b.presentacion
