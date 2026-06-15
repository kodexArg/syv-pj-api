"""Phases 1-7 are reproducible by seed (generacion-procedural)."""

from __future__ import annotations

import asyncio

from personajes.adapters.catalog.files import FileCatalog
from personajes.adapters.prose.stub import StubProseProvider
from personajes.generation.pipeline import generate_character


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
    a, _ = _gen("rep-1", "fuerzas_armadas", "sargento")
    b, _ = _gen("rep-1", "fuerzas_armadas", "sargento")
    assert a.identity.name == b.identity.name
    assert a.identity.gender == b.identity.gender
    assert a.identity.age == b.identity.age
    assert a.attributes == b.attributes
    assert a.tags == b.tags


def test_attributes_are_deterministic_by_rank():
    # Rank table is zero-randomness; any seed yields the same attributes.
    a, _ = _gen("x", "iglesia", "canonigo")
    b, _ = _gen("y", "iglesia", "canonigo")
    assert a.attributes.cuerpo == b.attributes.cuerpo == 3
    assert a.attributes.mente == b.attributes.mente == 4
    assert a.attributes.alma == b.attributes.alma == 6


def test_ephemeral_has_no_slug_and_no_canonization():
    char, _ = _gen("rep-2")
    assert char.identity.slug is None
    assert char.metadata.canonizado_en is None
    assert char.history == []
