# syv-personajes

> [!warning] Proyecto en SDD — el contrato primero, el código después
> Este repositorio está en fase de **diseño dirigido por especificación (SDD)**.
> Hay decisiones tomadas (este README + los [ADRs](./.claude/rules/)) pero
> todavía **no hay implementación**. Describe qué será y bajo qué reglas.

**El motor del juego de _Subordinación y Valor_** propuesto en
[`syv-pj`](../syv-pj/): la **lógica de negocio y la API**, **agnóstica al
frontend**. No renderiza nada — clasifica, genera, valida y entrega personajes;
quien consuma la API decide la interfaz (web, escritorio, Godot, lo que venga).

## Stack

- **FastAPI + Pydantic** (Python 3.13), **`async`-first**: todo handler es
  `async def`. Pydantic es el contrato como código; FastAPI, el borde HTTP
  (ASGI-nativo). Decisión en [ADR-001](./.claude/rules/adr-001-stack-fastapi-uv-async.md).
- **`uv`** para gestión de paquetes y entorno — nunca `pip`.
- **TDD contract-first**: cada endpoint nace de un test derivado de `API.md`.
  Decisión en [ADR-002](./.claude/rules/adr-002-tdd-contract-first.md).

## El contrato — `API.md`

[`API.md`](./API.md) es un **symlink** a [`../syv-pj/API.md`](../syv-pj/API.md):
la fuente de verdad (SSOT) del contrato HTTP. Desde este repo es **solo
lectura** — ver [ADR-003](./.claude/rules/adr-003-api-md-read-only.md). Si el
contrato necesita cambiar, se cambia en `syv-pj`, con orden explícita.

Mientras los repos conviven como hermanos en el vault SyV y el despliegue se
arma con `wrangler` desde acá, el symlink resuelve en tiempo de _bundle_ y no
hay que copiar ni vendorizar el archivo.

## Lengua: inglés en el código, contrato en castellano

El código va en **inglés estricto** (identificadores, funciones, clases,
comentarios, tests). La **superficie HTTP** — rutas y nombres de campos —
reproduce _verbatim_ `API.md`, que está en `snake_case_castellano`
(`/personaje`, `identidad.slug`, `metadatos.canonizado_en`). No se traduce el
contrato. Decisión en
[ADR-004](./.claude/rules/adr-004-english-code-spanish-contract.md).

## Despliegue: Cloudflare (intención futura, fuera de scope)

> [!important] No se toca hasta terminar el proyecto
> El despliegue queda **fuera de scope hasta que la API esté completa y verde**.
> Se documenta acá solo como **intención futura**, para no perder el rumbo — no
> es trabajo activo.

El destino elegido es **Cloudflare como Python Worker** (Pyodide/workerd): la app
FastAPI corre como ASGI y se publica con `wrangler`, **sin Docker** — la lógica es
Python puro y agnóstica. El binding nativo **`env.AI`** (Workers AI) será el
camino para la **generación de prosa por LLM** (`GET /generar`, fase 4 del
contrato): el "worker de AI" previsto. Docker solo reaparecería como escape hatch
(Cloudflare Containers, plan Paid) si Pyodide limitara una dependencia. Decisión y
consecuencias en
[ADR-005](./.claude/rules/adr-005-deploy-cloudflare-python-workers.md).

## Decisiones y trabajo futuro

- **Decisiones (ADRs):** viven en [`.claude/rules/`](./.claude/rules/) — son a
  la vez registro de decisión y regla operativa para agentes.
- **Lo que viene:** la hoja de ruta está en [`FUTURE.md`](./FUTURE.md).

## El ecosistema

- [`syv-pj`](../syv-pj/) — la spec del personaje (SSOT del contrato).
- [`syv-character-kit`](../syv-character-kit/) — catálogos y mocks.
- [`syv-docs`](../syv-docs/) — el universo (lore).
