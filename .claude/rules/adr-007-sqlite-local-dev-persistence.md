# ADR-007: SQLite (aiosqlite) as the local dev persistence adapter

**Status:** accepted · **Date:** 2026-06-15

**Decision:** the deferred persistence seam ([ADR-006](./adr-006-package-structure-ports-adapters.md))
gets a **durable local adapter**: **SQLite via `aiosqlite`**, behind the existing
`CharacterRepository` port. The port becomes **`async`**
([ADR-001](./adr-001-stack-fastapi-uv-async.md)). The in-memory adapter stays for
tests; SQLite becomes the default dev wiring.

> [!note] This does NOT supersede ADR-005
> [ADR-005](./adr-005-deploy-cloudflare-python-workers.md) defers **Cloudflare**
> (D1/KV/Durable Objects), not all persistence. SQLite is a **local** dev backend
> — no `wrangler`, no Worker binding, no Dockerfile. It does not advance the
> Cloudflare deploy; it removes the volatility of the in-memory store for dev.

**Rationale:**

- **Volatility was the only gap.** The in-memory repo already implements
  idempotency and slug-collision correctly; what it lacks is survival across
  restarts. SQLite closes exactly that, nothing more.
- **D1 *is* SQLite.** Schema and SQL transfer ≈ 1:1, so the future D1 adapter
  ([ADR-005](./adr-005-deploy-cloudflare-python-workers.md)) is a near-free swap
  — same seam, same queries.
- **Pay the async ripple once.** Durable backends (aiosqlite, and later D1) are
  async I/O. Making the port `async` now aligns it with reality and with
  ADR-001; `canonize` / `apply_event` become `async`. Doing it later would cost
  the same ripple twice.

## Rule

- The SQLite adapter lives in `adapters/storage/sqlite.py`. The domain and
  `generation/` **never import `aiosqlite`** — they depend only on
  `ports/storage.py` ([ADR-006](./adr-006-package-structure-ports-adapters.md)).
- The storage port is **`async def`**. Wiring (in-memory vs sqlite) changes only
  in `api/deps.py`.
- `aiosqlite` is added via **`uv add`**, never pip
  ([ADR-001](./adr-001-stack-fastapi-uv-async.md)).
- The DB file path is configuration (default `./var/kdx_pj.db`, gitignored), not
  hardcoded in the domain.
- Tests keep the in-memory adapter; the contract tests stay green after the swap
  ([ADR-002](./adr-002-tdd-contract-first.md)).
- **Escape hatch:** moving to D1/KV/DO still requires honoring ADR-005 (deferred
  until the project is done) — this ADR does not unlock that.

✓ `adapters/storage/sqlite.py` implementing the async `CharacterRepository`
✓ `uv add aiosqlite`
✗ importing `aiosqlite` inside `generation/` or `domain/`
✗ treating SQLite as the Cloudflare path (it is not — ADR-005 still governs D1)
