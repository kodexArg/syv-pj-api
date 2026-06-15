# REQUIREMENTS — SQLite dev persistence (aiosqlite)

Replace the volatile in-memory storage with a durable local SQLite adapter,
behind the existing `CharacterRepository` port, without touching the domain or
breaking ADR-005 (Cloudflare deferred).

## Goal

A development-grade durable store so canonical characters survive a restart,
while keeping the seam swappable for Cloudflare D1 later (D1 *is* SQLite, so the
SQL and schema transfer ≈ 1:1).

## Functional requirements

- Persist canonical `Character` sheets keyed by opaque `slug`.
- Honor the full `CharacterRepository` contract: `get`, `save`, `has_slug`,
  `find_by_seed`, `remember_seed`.
- Idempotency by `(semilla, faccion, rango) -> slug` survives restarts.
- Slug-collision check (`has_slug`) reads from the durable store.
- `save` is insert-or-replace (upsert).

## Non-functional / architectural

- **Async-first (ADR-001):** the storage port becomes `async`. Use `aiosqlite`.
  This is the one allowed ripple — `canonize` / `apply_event` in `services.py`
  become `async` and `await` the repo. Pay it once now so the future D1 swap is
  free.
- **Ports-and-adapters (ADR-006):** new adapter lives in
  `adapters/storage/sqlite.py`. The domain does not import `aiosqlite`. Wiring
  changes only in `api/deps.py`.
- **No Cloudflare, no ADR breach (ADR-005):** SQLite is a *local* dev backend,
  not a Worker binding. No `wrangler`, no D1, no Dockerfile.
- **No copy-by-reference leak:** `get` / `find_by_seed` return a freshly
  deserialized `Character` (not a live alias), matching how D1 will behave —
  closes the in-memory aliasing trap.
- **Config-driven path:** DB file path from env/config, default e.g.
  `./var/kdx_pj.db`. The file is gitignored.

## Schema (initial)

- `characters(slug TEXT PRIMARY KEY, data TEXT NOT NULL)` — `data` = serialized
  Character (JSON). Keeps mapping to D1 trivial; domain owns the shape.
- `seed_index(semilla TEXT, faccion TEXT, rango TEXT, slug TEXT,
  PRIMARY KEY (semilla, faccion, rango))` — `faccion`/`rango` normalized to `""`
  when absent (mirrors `_seed_key`).

> Open: store the full Character as a JSON blob (simplest, D1-portable) vs
> normalized columns. Recommendation: **JSON blob** now — the domain entity is
> the SSOT of shape; querying is only by slug/seed.

## Out of scope

- Cloudflare D1 / KV / Durable Objects (ADR-005, deferred).
- Migrations framework (single bootstrap `CREATE TABLE IF NOT EXISTS` is enough).
- Schema versioning, connection pooling tuning.

## Dependencies

- Add `aiosqlite` to the project deps via `uv add` (ADR-001 — never pip).

## TDD (ADR-002)

- Contract tests for the 11 endpoints stay green after the swap.
- New domain test: persistence survives a repo re-instantiation pointing at the
  same DB file (the property in-memory cannot satisfy).

## Steps (this task)

1. **REQUIREMENTS.md** — this file. ← await user review.
2. `pyproject.toml` — declare `aiosqlite`.
3. `uv add aiosqlite` / `uv sync` — install.
4. (later, separate go-ahead) port → async, adapter, wiring, tests.
