# Cloudflare Python Worker Runtime Rules

Governs `worker/` (`docs/adr/adr-005-deploy-cloudflare-python-workers.md`, `docs/adr/adr-009-d1-storage-adapter.md`).

- **No Threads (`async def` Dependencies Only):** Pyodide/`workerd` forbids spawning threads (`RuntimeError: can't start new thread`). Every FastAPI dependency in `src/personajes/api/deps.py` **must** be `async def` so Starlette does not dispatch it to a threadpool.
- **Bundle Non-Python Data Explicitly:** `wrangler` only ships `.py`/`.txt` for Python Workers by default. Keep `rules` for `**/*.yaml` and `**/*.md` in `worker/wrangler.jsonc` and stage `vendor/syv-pj/resources` via `worker/build.py` (`KDX_RESOURCES_PATH`).
- **Keep `aiosqlite` Out of the Worker Bundle:** Import `SqliteCharacterRepository` lazily inside `_local_repository()` only (`KDX_RUNTIME=worker` skips local SQLite seeding in `app.py`).
- **Per-Request Bindings from ASGI Scope:** Read `env.DB` (D1), `env.RETRATOS` (R2) and `env.AI` (Workers AI) per request from `request.scope.get("env")` in `api/deps.py`.
- **Zero Trust Access Guard (`workers_dev: false`):** Keep `workers_dev: false` and `preview_urls: false` in `worker/wrangler.jsonc`, and keep the fail-closed RS256 Access JWT check (`personajes.api.access_guard`) active in `worker/src/worker.py` before dispatching to FastAPI. It admits only `CF_ACCESS_ALLOWED_EMAIL` and, when set, the one Service Token in `CF_ACCESS_SERVICE_CLIENT_ID` (Godot client of `cadena-de-mando`).
- **No Docker / Paid Containers Without an ADR:** Stay on Python Workers (`uvx --from workers-py pywrangler deploy` from `worker/`). Never add a `Dockerfile` or `containers` config unless hitting a verified Pyodide/CPU/memory limit and recording a new ADR.
- **Tooling Policy:** Use `uv` / `uvx` and `bun` / `bunx` — never `pip`, `npm`, or `npx`.
