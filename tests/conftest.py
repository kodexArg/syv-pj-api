"""Shared fixtures. A fresh in-memory repository per test (singletons are global)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from kdx_pj_api.api import deps
from kdx_pj_api.api.app import create_app


@pytest.fixture(autouse=True)
def _reset_state():
    # Drop the cached singletons so each test starts with empty storage.
    deps.get_repository.cache_clear()
    deps.get_encounter_plates.cache_clear()
    yield


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())
