"""Phases 1-7 are reproducible by seed (generacion-procedural)."""

from __future__ import annotations

import asyncio

from kdx_pj_api.adapters.catalog.files import FileCatalog
from kdx_pj_api.adapters.prose.stub import StubProseProvider
from kdx_pj_api.generation.pipeline import generate_character


def _gen(semilla, faccion=None, rango=None):
    return asyncio.run(
        generate_character(
            catalog=FileCatalog(),
            prose_provider=StubProseProvider(),
            faccion=faccion,
            rango=rango,
            semilla=semilla,
        )
    )


def test_same_seed_same_deterministic_output():
    a, _ = _gen("rep-1", "confederados", "fusilero")
    b, _ = _gen("rep-1", "confederados", "fusilero")
    assert a.identity.name == b.identity.name
    assert a.identity.gender == b.identity.gender
    assert a.identity.age == b.identity.age
    assert a.attributes == b.attributes
    assert a.tags == b.tags


def test_attributes_are_deterministic_by_rank():
    # Rank table is zero-randomness; any seed yields the same attributes.
    a, _ = _gen("x", "confederados", "lider_de_escuadra")
    b, _ = _gen("y", "ejercito_rojo", "lider_de_escuadra")
    assert a.attributes.fis == b.attributes.fis == 3
    assert a.attributes.tac == b.attributes.tac == 5
    assert a.attributes.men == b.attributes.men == 6


def test_ephemeral_has_no_slug_and_no_canonization():
    char, _ = _gen("rep-2")
    assert char.identity.slug is None
    assert char.metadata.canonizado_en is None
    assert char.history == []
