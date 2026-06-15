"""FastAPI application factory — composes the ASGI app and mounts the routers.

Vault: #syv/pj/api · [[API]]
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from .. import __version__
from ..adapters.storage.catalog_seed import seed_catalog
from .deps import get_catalog, get_db_path
from .routers import canonizar, generar, meta, personaje

_DESCRIPTION = (
    "Motor del juego *Subordinación y Valor*: generación procedural de personajes "
    "(pipeline de 8 fases) y su ciclo de vida canónico. Agnóstico al frontend. "
    "La prosa (fase 8) está mockeada con lorem ipsum tras el puerto `ProseProvider`."
)


@asynccontextmanager
async def _lifespan(app: FastAPI):
    # Seed the catalog (factions/subfactions) into the durable DB at startup.
    await seed_catalog(get_db_path(), get_catalog())
    yield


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
    return app


app = create_app()
