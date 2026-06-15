# FUTURE.md — syv-personajes

> [!note] Qué es este archivo
> `FUTURE.md` es la **hoja de ruta**: las tareas que vienen, en orden. No repite
> el _qué_ (eso está en [`README.md`](./README.md)) ni el _porqué_ (eso está en
> los ADRs de [`.claude/rules/`](./.claude/rules/)). Solo enumera el siguiente
> trabajo y enlaza la decisión que lo gobierna.

El orden de implementación lo manda el TDD contract-first
([ADR-002](./.claude/rules/adr-002-tdd-contract-first.md)): primero el test que
codifica el contrato de `API.md`, después el handler.

## Fase 0 — Andamiaje y "hello world" (objetivo inmediato)

El primer hito tangible: **una app FastAPI que levanta y devuelve `200`.** Sobre
esa base verde se construye todo lo demás.

- [ ] Entorno de dev/test con `uv`: `pytest`, `httpx` (cliente ASGI),
      `pytest-asyncio`, `ruff`. → [ADR-001](./.claude/rules/adr-001-stack-fastapi-uv-async.md)
- [ ] App FastAPI mínima + test que afirme **`200`** — el "hello world" verde.
- [ ] Esqueleto **ports-and-adapters**: `domain/`, `generation/phases/`, `ports/`,
      `adapters/` (con `prose/stub.py`), `api/`, `resources/`, `tests/`.
      → [ADR-006](./.claude/rules/adr-006-package-structure-ports-adapters.md)
- [ ] Arnés de tests que afirme rutas, status y `snake_case_castellano` _verbatim_
      contra `API.md`. → [ADR-004](./.claude/rules/adr-004-english-code-spanish-contract.md)

## Fase 1 — Endpoints (TDD, en orden de dependencia)

Los 11 endpoints viven en la tabla §6 de [`API.md`](./API.md). Orden sugerido,
de menos a más acoplado:

- [ ] **Catálogos `/meta/*`** (lectura pura, sin estado): `GET /meta/{categoria}`,
      `/meta/facciones`, `/meta/rangos`, `/meta/tipos_hito`.
- [ ] **`GET /meta/encuentro/nuevo`** — patente opaca `^[A-Z0-9]{8}$`, única.
- [ ] **`GET /personaje`** — efímero determinístico por `(semilla, faccion, rango)`,
      campos derivados, poda por `campos=`, filtro `tag` en Y lógico, `409` si la
      combinación es inviable.
- [ ] **`GET /generar`** — el pipeline procedural completo; equivalente de
      `GET /personaje`. La prosa (fase final) se expone como puerto async
      `ProseProvider` ([ADR-006](./.claude/rules/adr-006-package-structure-ports-adapters.md));
      el adaptador stub sirve ahora, el de Workers AI queda diferido — ver
      _Fuera de scope_ abajo.
- [ ] **`POST /canonizar`** — persiste el efímero, slug `^[A-Z0-9]{8}$`, idempotente
      por `(semilla, faccion, rango)`. Depende de la Fase 2.
- [ ] **`GET /personaje/{slug}`** y **`GET /personaje/{slug}/historial`** — lectura
      del canonizado (`404` si no existe).
- [ ] **`POST /personaje/{slug}/evento`** — registra un hito y aplica su efecto
      (tabla de tipos en `API.md` §1); `404`/`409` según corresponda.

## Fase 2 — Persistencia (decisión pendiente)

La canonización exige almacenamiento durable + idempotencia + unicidad de
patentes. **Decidir** entre **D1** (SQLite), **KV** o **Durable Objects**. Saldrá
un ADR cuando se elija. Los efímeros (`GET /personaje`, `GET /generar`) no la
necesitan.

## Fuera de scope — Cloudflare (intención futura)

> [!important] No se toca hasta terminar absolutamente todo
> Despliegue y backing de IA quedan **fuera de scope hasta que la API esté
> completa y verde**. Se documentan acá solo como **intención futura**, para no
> perder el rumbo. No son trabajo activo.

- Adaptador de **prosa por LLM** con **Workers AI** (`env.AI.run("@cf/...")`) tras
  el puerto de dominio de la Fase 1.
- **Despliegue** del Python Worker con `wrangler` (`wrangler.jsonc`, `[ai] binding`);
  verificación del contrato en vivo contra `API.md`.
- Escape hatch a Cloudflare Containers (Docker, plan Paid) _solo_ si Pyodide limita.
- Todo gobernado por [ADR-005](./.claude/rules/adr-005-deploy-cloudflare-python-workers.md).

## Steering — rumbo (2026-06-14)

Lo que viene pensándose sobre la dirección del proyecto:

- El foco inmediato es **dejar todo en orden**: andamiaje + un **hello world en
  FastAPI que devuelva `200`**. Sin esa base verde no se avanza.
- Recién con la casa ordenada se entra al **proceso intrincado de la lógica de
  negocio**: lo **determinista** (atributos por rol/rango, campos derivados,
  efectos de hito) y lo **azaroso** (sorteos ponderados, semillas reproducibles)
  — el corazón del motor.
- **Cloudflare queda fuera de scope hasta terminar absolutamente todo.** Es
  destino, no etapa: se documenta como intención y no se ejecuta hasta el final.
