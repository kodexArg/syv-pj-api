# ADR-002: TDD contract-first sobre `API.md`

**Estado:** aceptado · **Fecha:** 2026-06-14

**Decisión:** se programa con **TDD dirigido por el contrato**. Cada endpoint
nace de un test que codifica su contrato en [`API.md`](../../API.md) **antes** de
escribir el handler.

**Razón:** `API.md` es la SSOT del contrato HTTP. Si el test afirma el contrato,
el rojo→verde garantiza que la implementación lo cumple, no que lo reinventa.

## Regla

- Ningún handler se escribe sin un test que **falle primero** y afirme: método y
  ruta exactos, código de estado (incluidos los `404`/`409` del contrato), y la
  forma de la respuesta con sus nombres de campo `snake_case_castellano`
  (ver [ADR-004](./adr-004-english-code-spanish-contract.md)).
- La meta de cobertura son los **11 endpoints** de la tabla §6 de `API.md`.
- Si el test y `API.md` discrepan, **manda `API.md`** — se corrige el test, no el
  contrato (que además es read-only: [ADR-003](./adr-003-api-md-read-only.md)).

✓ test de `409` para combinación de `tag` inviable en `GET /personaje`, antes del handler
✗ implementar el handler y después "agregarle tests"
