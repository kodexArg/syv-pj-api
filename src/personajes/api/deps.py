"""Dependency wiring — the composition root.

Picks the concrete adapters for this deployment and exposes them as singletons.
Swapping the prose stub for Workers AI, or the in-memory repo for D1, happens
here and nowhere else.

"""

from __future__ import annotations

import os
from functools import lru_cache

from fastapi import Request

from ..adapters.catalog.files import FileCatalog
from ..adapters.image_prompt.stub import StubImagePromptProvider
from ..adapters.portraits.files import FilePortraitStore
from ..adapters.prose.stub import StubProseProvider
from ..ports.catalog import CatalogProvider
from ..ports.image_prompt import ImagePromptProvider
from ..ports.portraits import PortraitStore
from ..ports.prose import ProseProvider
from ..ports.storage import CharacterRepository
from .services import EncounterPlates

# Durable local dev backend (ADR-007). Path is configuration, not hardcoded.
_DB_PATH = os.environ.get("KDX_PJ_DB", "./var/kdx_pj.db")


def get_db_path() -> str:
    return _DB_PATH


def _env_d1(request: Request):
    """The D1 binding (`env.DB`) when running on the Worker, else None (ADR-009).

    The Cloudflare ASGI bridge injects the Worker `env` into the request scope;
    locally there is no scope `env`, so this returns None and we fall back to the
    SQLite dev backend (ADR-007).
    """
    env = request.scope.get("env")
    if env is None:
        return None
    return getattr(env, "DB", None)


# The FastAPI dependencies below are `async def` on purpose: a *sync* dependency
# is dispatched to a threadpool by Starlette (`run_in_threadpool`), and the
# Pyodide/workerd runtime forbids spawning threads (`RuntimeError: can't start
# new thread`). Async dependencies run on the event loop directly. The cached
# singletons stay sync helpers (ADR-009).


@lru_cache
def _catalog() -> CatalogProvider:
    return FileCatalog()


@lru_cache
def _prose() -> ProseProvider:
    return StubProseProvider()


@lru_cache
def _image_prompt() -> ImagePromptProvider:
    return StubImagePromptProvider()


@lru_cache
def _local_repository() -> CharacterRepository:
    # SQLite is the durable LOCAL dev backend (ADR-007); imported lazily so the
    # Worker bundle never needs aiosqlite (no Pyodide wheel, not used on D1).
    from ..adapters.storage.sqlite import SqliteCharacterRepository

    return SqliteCharacterRepository(_DB_PATH)


@lru_cache
def _encounter_plates() -> EncounterPlates:
    return EncounterPlates()


async def get_catalog() -> CatalogProvider:
    return _catalog()


async def get_prose() -> ProseProvider:
    return _prose()


async def get_image_prompt() -> ImagePromptProvider:
    return _image_prompt()


async def get_repository(request: Request) -> CharacterRepository:
    """Pick the storage adapter for this request: D1 on the Worker, SQLite local.

    Wiring lives only here (ADR-006). On the Worker the D1 binding is per-request
    (carried in the ASGI scope), so the repo is built per-request; D1's own
    connection pooling makes that cheap. Locally it is the cached SQLite singleton.
    """
    d1 = _env_d1(request)
    if d1 is not None:
        from ..adapters.storage.d1 import D1CharacterRepository

        return D1CharacterRepository(d1)
    return _local_repository()


async def get_encounter_plates() -> EncounterPlates:
    return _encounter_plates()


_PORTRAITS_DIR = os.environ.get("KDX_RETRATOS_DIR", "./var/retratos")


@lru_cache
def _local_portraits() -> PortraitStore:
    return FilePortraitStore(_PORTRAITS_DIR)


async def get_portraits(request: Request) -> PortraitStore:
    """R2 (`env.RETRATOS`) on the Worker, a local folder in dev."""
    env = request.scope.get("env")
    bucket = getattr(env, "RETRATOS", None) if env is not None else None
    if bucket is not None:
        from ..adapters.portraits.r2 import R2PortraitStore

        return R2PortraitStore(bucket)
    return _local_portraits()
