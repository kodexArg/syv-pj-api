# ADR-005: Deploy to a Cloudflare Python Worker (no Docker)

**Status:** accepted — **ACTIVE: deployed live** (the "deferred" clause is
superseded by [ADR-009](./adr-009-d1-storage-adapter.md), by explicit user
`/goal`, 2026-06-16) · **Date:** 2026-06-14

**Decision:** the engine is deployed as a **Cloudflare Python Worker**
(Pyodide/workerd): the FastAPI app runs as an **ASGI** application and ships via
**`wrangler`**. **No Docker.**

> [!important] The target stands; the work is now done
> This decision froze the deployment **target**, originally as future intent. As
> of [ADR-009](./adr-009-d1-storage-adapter.md) it is **live**: `syv-pj-api` →
> `https://syv-pj-api.gcavedal.workers.dev`, FastAPI behind the Pyodide ASGI
> bridge, backed by **D1**. The target (Python Worker, no Docker, `env.AI` for
> future prose) is unchanged; only its status moved from deferred to active.

**Rationale:** the logic is pure, framework-agnostic Python with no heavy native
dependencies → it fits the Pyodide runtime. The native **`env.AI`** (Workers AI)
binding is the direct path for the future LLM prose generation (the prose phase of
the generation flow / `GET /generar`): the anticipated "AI worker", with no
separate service. The deploy is as simple as possible — `wrangler deploy`, no image
build, no Containers Paid plan, no provisioning latency.

## Consequences

- **`uv`** manages the **local** dev/test environment
  ([ADR-001](./adr-001-stack-fastapi-uv-async.md)); bundling to the Worker follows
  Pyodide rules (pure / provided wheels).
- `wrangler.jsonc` declares the Worker entrypoint and, when LLM prose arrives,
  `"ai": { "binding": "AI" }` → consumed as `env.AI.run("@cf/...")`.
- The `API.md` symlink resolves at bundle time because the deploy is built from the
  vault, with `syv-pj` present as a sibling repo
  ([ADR-003](./adr-003-api-md-read-only.md)).

## Rule

- Do **not** introduce a `Dockerfile` or a `wrangler` `containers` block while the
  Python Worker path is viable.
- **Escape hatch (the only re-entry of Docker):** if a dependency has no
  Pyodide-compatible wheel, or runtime CPU/memory/time limits are hit, **stop and
  record an ADR** that switches to **Cloudflare Containers** (Dockerfile, Paid plan,
  linking Durable Object). Do not jump to Docker without that ADR.

✓ `wrangler deploy` of a Python Worker with `env.AI` for the prose
✗ adding a `Dockerfile` "just in case" before hitting a real limit
