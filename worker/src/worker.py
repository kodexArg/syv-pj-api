"""Cloudflare Python Worker entrypoint for syv-personajes (ADR-005, ADR-009).

The FastAPI engine runs unchanged behind the Pyodide ASGI bridge: `asgi.fetch`
drives the app per request and injects the Worker `env` into the ASGI scope, so
`api/deps.py` can pick the D1 storage adapter (`env.DB`) per request. No uvicorn.

Two env knobs are set before importing the app:
  - `KDX_RUNTIME=worker` so the lifespan skips the local-SQLite catalog seed
    (D1 is per-request, not available at startup; the /meta routes read the
    catalog straight from the bundled `resources/`).
  - `KDX_RESOURCES_PATH` pointed at the `resources/` bundled next to this file,
    so `FileCatalog` finds the catalog in the Pyodide virtual filesystem.
"""

import os
from pathlib import Path

os.environ["KDX_RUNTIME"] = "worker"
os.environ.setdefault(
    "KDX_RESOURCES_PATH", str(Path(__file__).resolve().parent / "resources")
)

from personajes.api.app import app  # noqa: E402

from workers import WorkerEntrypoint  # noqa: E402


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        import asgi

        return await asgi.fetch(app, request.js_object, self.env)
