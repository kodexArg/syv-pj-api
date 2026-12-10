# syv-pj-api (`syv-personajes`)

Motor procedural y API HTTP de personajes para el universo de _Subordinación y Valor_, implementación de la especificación [`syv-pj`](https://github.com/kodexArg/syv-pj). **Agnóstico al frontend:** genera, valida, canoniza y evoluciona fichas de personajes listas para ser consumidas por web, escritorio o juego ([`cadena-de-mando`](https://github.com/kodexArg/cadena-de-mando)).

## Arquitectura

- **FastAPI + Pydantic** (Python >=3.13, `async`-first) gestionado con **`uv`**.
- **Ports & Adapters** ([ADR-006](./docs/adr/adr-006-package-structure-ports-adapters.md)):
  - `domain/`: entidades y reglas de tags en stdlib pura.
  - `generation/`: `Planner` de 8 fases con RNG sembrado (`PortableRng`) — 7 fases síncronas (18 resolvers) y 1 frontera asíncrona para narrativa (`phase_8` → `ProseProvider`), además del ensamblador determinista de workflows ComfyUI.
  - `ports/` y `adapters/`: catálogo desde `vendor/syv-pj/resources` (`FileCatalog`), persistencia dual (`SqliteCharacterRepository` local / `D1CharacterRepository` en Cloudflare), y puertos `ProseProvider` e `ImagePromptProvider` (hoy en stub; destino Workers AI `env.AI`).
- **Contrato SSOT (`API.md`):** symlink de solo lectura a `../syv-pj/API.md` ([ADR-003](./docs/adr/adr-003-api-md-read-only.md)). Código en inglés; rutas y campos JSON en `snake_case_castellano` _verbatim_ ([ADR-004](./docs/adr/adr-004-english-code-spanish-contract.md)).

## Inicio rápido

```bash
git clone --recursive https://github.com/kodexArg/syv-pj-api.git
cd syv-pj-api
uv sync
uv run python -m pytest
```

Si ya clonaste sin `--recursive`:

```bash
git submodule update --init --recursive
```

Levantar en local (usa SQLite en `./var/kdx_pj.db`):

```bash
KDX_RUNTIME=local uv run uvicorn personajes.api.app:app --host 127.0.0.1 --port 8010
```

## Despliegue en Cloudflare

La unidad de despliegue vive en [`worker/`](./worker/) (`src/worker.py` tras el puente ASGI de Pyodide + `wrangler.jsonc` + `schema.sql` para D1). Empaquetado y deploy con `uv` / `uvx`:

```bash
uv run python worker/build.py
cd worker && uvx --from workers-py pywrangler deploy
```

Consulta [`FUTURE.md`](./FUTURE.md) para el estado de la infraestructura, Workers AI y la hoja de ruta de las escuadras de Confederación y Ejército Rojo.

## Documentación

- [`AGENTS.md`](./AGENTS.md) — contexto operativo para agentes y mapa del repositorio.
- [`.claude/rules/`](./.claude/rules/) — reglas activas del harness.
- [`docs/adr/`](./docs/adr/) — registro de decisiones de arquitectura (`ADR-001` a `ADR-009`).
- [`FUTURE.md`](./FUTURE.md) — próximos hitos.
