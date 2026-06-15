# AGENTS.md — kdx-pj-api

Contexto para agentes que trabajan en este repo. Para la descripción completa, ver
[`README.md`](./README.md).

**Qué es:** el motor (lógica de negocio + API) del juego _Subordinación y Valor_,
implementación de la spec [`syv-pj`](../syv-pj/). **Agnóstico al frontend.**

**Stack previsto:** FastAPI + Pydantic (Python 3.13), Docker, despliegue tentativo
vía `wrangler` a Cloudflare.

**Estado:** esqueleto. Todavía no hay código.

## Reglas

- Python > Bash; usar `uv`, no `pip`.
- `API.md` es un **symlink** a `../syv-pj/API.md` (SSOT del contrato HTTP). **No
  editarlo desde acá** — se edita en `syv-pj` (y eso solo con orden explícita).
- La lógica de dominio se mantiene **agnóstica al framework**: se piensa en
  **entidades**, no en clases de un framework. Ver el `AGENTS.md` raíz del vault SyV.
- `syv-pj/` es la especificación: read-only salvo orden explícita.
