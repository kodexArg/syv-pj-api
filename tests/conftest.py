"""Shared fixtures. Tests run on the in-memory repository (durable SQLite is the
dev wiring; tests override it for isolation and speed — ADR-007)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from personajes.adapters.portraits.memory import InMemoryPortraitStore
from personajes.adapters.storage.memory import InMemoryCharacterRepository
from personajes.api import deps
from personajes.api.app import create_app


@pytest.fixture(autouse=True)
def _reset_state():
    # Drop cached singletons so each test starts clean.
    deps._encounter_plates.cache_clear()
    yield


@pytest.fixture
def client() -> TestClient:
    app = create_app()
    repo = InMemoryCharacterRepository()  # one instance per test (a singleton within it)
    portraits = InMemoryPortraitStore()
    app.dependency_overrides[deps.get_repository] = lambda: repo
    app.dependency_overrides[deps.get_portraits] = lambda: portraits
    return TestClient(app)
