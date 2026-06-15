"""Shared fixtures. Tests run on the in-memory repository (durable SQLite is the
dev wiring; tests override it for isolation and speed — ADR-007)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from kdx_pj_api.adapters.storage.memory import InMemoryCharacterRepository
from kdx_pj_api.api import deps
from kdx_pj_api.api.app import create_app


@pytest.fixture(autouse=True)
def _reset_state():
    # Drop cached singletons so each test starts clean.
    deps.get_encounter_plates.cache_clear()
    yield


@pytest.fixture
def client() -> TestClient:
    app = create_app()
    repo = InMemoryCharacterRepository()  # one instance per test (a singleton within it)
    app.dependency_overrides[deps.get_repository] = lambda: repo
    return TestClient(app)
