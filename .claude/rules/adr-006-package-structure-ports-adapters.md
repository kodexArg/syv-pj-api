# ADR-006: Package structure — ports-and-adapters, async isolated at the prose seam

**Status:** accepted · **Date:** 2026-06-14

**Decision:** the package is organized as **ports-and-adapters (hexagonal)**. A
**framework-agnostic domain core** — entities + the **generation pipeline** —
depends only on **ports** (interfaces); FastAPI, the LLM, and persistence are
**adapters** at the edges. The generation pipeline mirrors the **phase order** of
the `generacion-procedural` flow (SSOT in `syv-pj/docs/`, read-only). The **prose
phase is an async I/O boundary** (it reaches an LLM), isolated behind a port.

> [!note] What this ADR decides — and what it does not
> It fixes the **seams** (where the domain meets FastAPI, the LLM, persistence, and
> configuration), **not the execution model of each phase**. Whether any given
> generation phase is synchronous, pure, or anything else is left open and decided
> per phase, when that phase is built. The only execution boundary asserted here is
> the **prose phase**: it calls an LLM, so it is `async` and lives behind a port.

**Rationale:** the domain demands it. Three pieces are **deferred / out of scope** —
LLM prose (Workers AI), persistence (D1/KV/DO), and the Cloudflare deploy
([ADR-005](./adr-005-deploy-cloudflare-python-workers.md)) — so they **must live
behind seams**, or the phases and the HTTP edge could not be built now. Also, per
`generacion-procedural`:

- **Configuration-driven**: attribute tables, draw weights, quotas, cross-constraints,
  and name deposits live in `resources/` as **data**, not in code. Changing a rule
  means editing config, not code.
- **Portable, seeded randomness**: a single `rng` module concentrates the draws and
  is seeded, so the procedural draws are reproducible.
- **The async boundary stays localized at one port** (the prose), not smeared across
  the domain — that is precisely why the structure matters.

## Concrete shape

```
src/kdx_pj_api/
  domain/        # entities (Character, Attributes, Milestone…) + derived fields. No framework.
  generation/
    pipeline.py  # orchestrates the phases in order; awaits the prose port
    phases/      # affiliation · identity · attributes · training · aspects · bonds · equipment · prose
    rng.py       # portable randomness, seeded for reproducibility
  ports/         # interfaces (Protocols): ProseProvider (async) · CharacterRepository · CatalogProvider
  adapters/
    prose/       # stub.py (now: TDD without an LLM) · workers_ai.py (FUTURE, out of scope)
    storage/     # (FUTURE) d1 / kv / durable_objects
    catalog/     # files.py — loads catalogs/tables/deposits from resources/
  api/           # FastAPI edge (ASGI)
    app.py       # composes the app, injects adapters
    routers/     # routes verbatim in Spanish: personaje · generar · canonizar · meta
    contracts/   # Pydantic models with Spanish aliases (the entity's portable shape)
resources/       # CONFIGURATION, not code (data named after the contract): nombres/ · atributos/ · catalogos/ · pesos/
tests/           # contract/ (TDD vs API.md) · domain/ (phases + seed reproducibility)
```

## Rule

- The **domain does not import** FastAPI, `wrangler`, or an LLM/DB client: it
  depends only on `ports/`. Dependencies point **inward**.
- Every **quantitative rule** (weights, tables, quotas, constraints, deposits) lives
  in `resources/`, never hardcoded.
- **One phase = one module** under `generation/phases/`, in `generacion-procedural`
  order.
- Deferred pieces plug in as adapters: today `prose/stub.py`; Workers AI and
  persistence arrive as new adapters **without touching the domain**
  ([ADR-005](./adr-005-deploy-cloudflare-python-workers.md)).
- English names; the contract Spanish appears only in `api/routers/` and the
  `api/contracts/` aliases
  ([ADR-004](./adr-004-english-code-spanish-contract.md)).

✓ `ports/prose.py`: `async def write(...)` — the prose seam that reaches the LLM
✓ `adapters/catalog/files.py` reads the rank→attributes table from `resources/atributos/`
✗ an LLM HTTP client imported inside `generation/`
✗ the rank→attributes table hardcoded in Python
