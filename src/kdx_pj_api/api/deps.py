"""Dependency wiring — the composition root.

Picks the concrete adapters for this deployment and exposes them as singletons.
Swapping the prose stub for Workers AI, or the in-memory repo for D1, happens
here and nowhere else.

Vault: #syv/pj/api · [[API]]
"""

from __future__ import annotations

from functools import lru_cache

from ..adapters.catalog.files import FileCatalog
from ..adapters.prose.stub import StubProseProvider
from ..adapters.storage.memory import InMemoryCharacterRepository
from ..ports.catalog import CatalogProvider
from ..ports.prose import ProseProvider
from ..ports.storage import CharacterRepository
from .services import EncounterPlates


@lru_cache
def get_catalog() -> CatalogProvider:
    return FileCatalog()


@lru_cache
def get_prose() -> ProseProvider:
    return StubProseProvider()


@lru_cache
def get_repository() -> CharacterRepository:
    return InMemoryCharacterRepository()


@lru_cache
def get_encounter_plates() -> EncounterPlates:
    return EncounterPlates()
