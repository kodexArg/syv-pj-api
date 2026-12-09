# ADR-009: D1 storage adapter + live Cloudflare Python Worker deploy

**Status:** accepted · **Date:** 2026-06-16

**Decision:** the engine is **deployed live** as a Cloudflare **Python Worker**
backed by **D1**. This activates [ADR-005](./adr-005-deploy-cloudflare-python-workers.md)
(which froze the *target* but deferred execution) and adds D1 as a durable
production storage adapter behind the existing `CharacterRepository` port
([ADR-006](./adr-006-package-structure-ports-adapters.md)).

> [!note] Relationship to prior ADRs
> - **Supersedes the "deferred / out of scope" clause of ADR-005.** The deploy is
>   now ACTIVE, by explicit user `/goal`. ADR-005's *target* (Python Worker, no
>   Docker, `env.AI` for future prose) still holds.
> - **Extends ADR-007.** SQLite remains the local-dev backend; D1 is its
>   production twin. D1 *is* SQLite, so the adapter is a near-1:1 mirror of
>   `adapters/storage/sqlite.py` — same two tables, same JSON-blob encoding.
> - **The domain is untouched** (ADR-006): D1 plugs in as a new edge adapter.

## What was built

- **`adapters/storage/d1.py`** — `D1CharacterRepository`, driving the native
  `env.DB` D1 binding through its prepared-statement API
  (`prepare().bind().run()/.first()`, all awaitable from Pyodide). `first()`
  returns a Python `dict` (subscript access: `row["data"]`) or `None`. Tables
  (`characters`, `seed_index`) are created lazily (`CREATE TABLE IF NOT EXISTS`)
  and also applied at deploy time via `worker/schema.sql`.
- **Wiring in `api/deps.py`** — `get_repository` reads the Worker `env` from the
  ASGI request scope (`request.scope["env"]`, injected by the Cloudflare ASGI
  bridge). When `env.DB` is present it builds a per-request `D1CharacterRepository`;
  otherwise it falls back to the cached local SQLite singleton. Wiring lives only
  here.
- **`worker/`** — the deploy unit: `src/worker.py` (the `WorkerEntrypoint`,
  `asgi.fetch(app, request.js_object, self.env)` — no uvicorn), `wrangler.jsonc`
  (`compatibility_flags: ["python_workers","python_dedicated_snapshot"]`, the D1
  binding, and `rules` to bundle `.yaml`/`.md` catalog data), `pyproject.toml`
  (deps: `fastapi`, `pydantic`, `pyyaml`, `markupsafe`), and a bundled copy of the
  `personajes` package + `resources/`.

## Hard-won runtime facts (Pyodide / workerd)

- **No threads.** Starlette runs *sync* dependencies in a threadpool; workerd
  forbids `threading` (`RuntimeError: can't start new thread`). Every FastAPI
  dependency in `api/deps.py` is therefore **`async def`** — they run on the event
  loop directly. (This is now a standing constraint for any new dependency.)
- **Data files must be declared.** wrangler ships only `.py`/`.txt` for Python
  Workers by default; the catalog also lives in `.yaml` and per-entry `.md`
  (frontmatter), so `wrangler.jsonc` `rules` includes them as Text modules, and
  they land in the Pyodide FS under the bundle root. `KDX_RESOURCES_PATH` points
  `FileCatalog` at the bundled `resources/` (ADR-008).
- **Lifespan runs on the Worker.** The ASGI bridge emits `lifespan.startup`, so
  the local SQLite catalog-seed in `app.py` is guarded by `KDX_RUNTIME=worker`
  and skipped (D1 is per-request, not available at startup; `/meta` reads the
  catalog straight from the bundled resources, not from a seeded table).
- **No `aiosqlite` in the bundle.** Imported lazily in `deps.py`/`catalog_seed.py`
  so it never loads on the Worker (no Pyodide wheel).

## Live deployment

- Worker: **`syv-pj-api`** → `https://syv-pj-api.gcavedal.workers.dev`
- D1: **`syv-pj`** (id `1db36528-17ce-47a0-82a8-dd6b9d4c73dc`), account
  `gcavedal@gmail.com`. Free plan — no Containers/paid features.
- Bundle: ~8.66 MB upload (well under the 25 MB limit).
- Deploy command: `uvx --from workers-py pywrangler deploy` (run from `worker/`;
  bun/uvx only, no npm/npx).

## Rule

- The D1 adapter lives in `adapters/storage/d1.py`. The domain and `generation/`
  **never import** it — they depend only on `ports/storage.py` (ADR-006).
- **Every FastAPI dependency is `async def`** (no threadpool on workerd).
- Bundling catalog data requires the `wrangler.jsonc` `rules` for `.yaml`/`.md`;
  do not assume non-`.py` files ship automatically.
- The escape hatch in ADR-005 still governs: a non-Pyodide wheel or a runtime
  limit means a new ADR for Cloudflare Containers — not a silent Docker jump.

✓ `D1CharacterRepository` over `env.DB`, selected per-request in `deps.py`
✓ live round-trip: `/generar` → `/canonizar` → `/personaje/{slug}` from D1
✗ a sync FastAPI dependency (threadpool → crash on workerd)
✗ relying on `.yaml`/`.md` shipping without a `rules` entry
