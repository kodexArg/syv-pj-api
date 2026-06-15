# ADR-001: Stack — FastAPI + uv + async-first

**Estado:** aceptado · **Fecha:** 2026-06-14

**Decisión:** el motor se implementa con **FastAPI + Pydantic** sobre **Python
3.13**, gestionado con **`uv`**, en estilo **`async`-first** (todo handler es
`async def`).

**Razón:** FastAPI da ASGI nativo y validación por Pydantic (el contrato como
código); `async`-first encaja con el _event loop_ del runtime de Cloudflare
Workers y con el I/O futuro (LLM vía `env.AI`, almacenamiento). `uv` es más
rápido y reproducible que `pip` y es la política de la máquina.

## Regla

- Gestionar paquetes y entorno **solo con `uv`** (`uv add`, `uv run`, `uv sync`).
  Nunca `pip` ni `requirements.txt` a mano.
- Todo endpoint y toda operación de I/O del dominio se declara `async def`.
- No introducir un framework web alternativo ni un ORM pesado sin un ADR que lo
  reemplace; el dominio se mantiene agnóstico (ver [ADR-004](./adr-004-english-code-spanish-contract.md)).

✓ `async def get_personaje(...) -> Personaje:` · `uv add fastapi`
✗ `def get_personaje(...)` (síncrono) · `pip install ...`
