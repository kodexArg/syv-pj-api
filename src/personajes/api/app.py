"""FastAPI application factory — composes the ASGI app and mounts the routers.

"""

from __future__ import annotations

import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .. import __version__, telemetry
from .deps import get_catalog, get_db_path, _local_repository
from .routers import aspecto, canonizar, escuadras, generar, meta, personaje, plantel

_DESCRIPTION = (
    "Motor del juego *Subordinación y Valor*: generación procedural de personajes "
    "(pipeline de 8 fases) y su ciclo de vida canónico. Agnóstico al frontend. "
    "La prosa (fase 8) está mockeada con lorem ipsum tras el puerto `ProseProvider`."
)

# On the Cloudflare Worker there is no startup-time SQLite to mirror the catalog
# into (D1 is per-request; aiosqlite has no Pyodide wheel). The /meta routes read
# the catalog straight from the bundled resources (FileCatalog), so the SQLite
# seed is a local-dev convenience only — skipped on the Worker (ADR-009).
_ON_WORKER = os.environ.get("KDX_RUNTIME") == "worker"


@asynccontextmanager
async def _lifespan(app: FastAPI):
    # Seed the catalog (factions/subfactions) into the durable local DB at startup.
    if not _ON_WORKER:
        from ..adapters.storage.catalog_seed import seed_catalog

        await seed_catalog(get_db_path(), await get_catalog())
    yield
    if not _ON_WORKER:
        await _local_repository().close()


def create_app() -> FastAPI:
    app = FastAPI(
        title="syv-personajes",
        version=__version__,
        description=_DESCRIPTION,
        lifespan=_lifespan,
    )
    app.include_router(personaje.router)
    app.include_router(generar.router)
    app.include_router(canonizar.router)
    app.include_router(meta.router)
    app.include_router(plantel.router)
    app.include_router(escuadras.router)
    app.include_router(aspecto.router)
    app.add_middleware(_ServerTiming)
    return app


class _ServerTiming:
    """Pure-ASGI middleware: `Server-Timing: app;dur=…, d1;dur=…;desc="<n> consultas"`."""

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        stats = telemetry.start()
        started = time.perf_counter()

        async def send_with_timing(message):
            if message["type"] == "http.response.start":
                app_ms = (time.perf_counter() - started) * 1000
                value = f'app;dur={app_ms:.1f}, d1;dur={stats.seconds * 1000:.1f};desc="{stats.queries} consultas"'
                guard = telemetry.guard_ms.get()
                if guard is not None:
                    value += f", acceso;dur={guard:.1f}"
                message.setdefault("headers", []).append((b"server-timing", value.encode()))
            await send(message)

        await self.app(scope, receive, send_with_timing)


app = create_app()
