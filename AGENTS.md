# AGENTS.md — syv-personajes

Contexto para agentes que trabajan en este repo. Para el **qué** y el **porqué**
completos, ver [`README.md`](./README.md); para el **qué viene**,
[`FUTURE.md`](./FUTURE.md). Las decisiones son reglas: viven en
[`.claude/rules/`](./.claude/rules/) como ADRs.

**Qué es:** el motor (lógica de negocio + API) del juego _Subordinación y Valor_,
implementación de la spec [`syv-pj`](../syv-pj/). **Agnóstico al frontend.**

**Estado:** SDD — contrato y decisiones tomadas, sin código todavía.

## Reglas duras

- **Stack:** FastAPI + Pydantic, Python 3.13, `async`-first; `uv`, nunca `pip`.
  → [ADR-001](./.claude/rules/adr-001-stack-fastapi-uv-async.md)
- **Estructura:** ports-and-adapters — dominio agnóstico + pipeline de 8 fases;
  la frontera async vive aislada en el puerto de prosa (`ProseProvider`).
  → [ADR-006](./.claude/rules/adr-006-package-structure-ports-adapters.md)
- **TDD contract-first:** ningún handler sin un test que falle primero, derivado
  de `API.md`. → [ADR-002](./.claude/rules/adr-002-tdd-contract-first.md)
- **`API.md` es SOLO LECTURA** desde acá (symlink a `../syv-pj/API.md`, SSOT del
  contrato). No editar, mover ni reescribir ni el symlink ni su destino.
  → [ADR-003](./.claude/rules/adr-003-api-md-read-only.md)
- **Inglés en el código; contrato en castellano** _verbatim_ desde `API.md` (no
  traducir rutas ni campos).
  → [ADR-004](./.claude/rules/adr-004-english-code-spanish-contract.md)
- **Despliegue:** **fuera de scope hasta terminar el proyecto** — solo intención
  futura. Destino: Cloudflare Python Worker (sin Docker), Workers AI vía `env.AI`.
  → [ADR-005](./.claude/rules/adr-005-deploy-cloudflare-python-workers.md)
- **Dominio agnóstico al framework:** se piensa en **entidades**, no en clases de
  un framework. Ver el `AGENTS.md` raíz del vault SyV.
- **`resources/` vive en el submódulo `vendor/syv-pj`, NO local.** El catálogo
  (catálogos, rangos, roles, facciones, subfacciones, nombres, personajes) fue
  externalizado a [`syv-pj`](https://github.com/kodexArg/syv-pj) y se consume vía
  **git submodule** en `vendor/syv-pj/resources`. **Tras clonar:** `git submodule
  update --init --recursive`, o el loader no encuentra los datos. **Nunca** vuelvas
  a meter un `resources/` local en este repo. Path overridable con
  `KDX_RESOURCES_PATH`. → [ADR-008](./.claude/rules/adr-008-resources-via-syv-pj-submodule.md)
- **Datos en YAML/Markdown, nunca JSON.** Para `resources/` (catálogos, tablas,
  reglas, depósitos) y cualquier dato editable a mano: usar `*.yaml` (o `*.md`
  con frontmatter cuando sea prosa). **No introducir `*.json`** si un `*.yaml` o
  `*.md` sirve. JSON solo en el borde de transporte (payloads HTTP, blobs en DB).
- **Slugs cortos y sin ambigüedad.** El tag ya da contexto por su categoría: usar
  el slug mínimo que siga siendo único en su eje (`aspecto.tirador`, no
  `aspecto.tirador_experto`; `aspecto.veterano`, no `aspecto.veterano_de_campo`).
  Nada de slugs confusos o compuestos que mezclen dos ideas — partirlos o
  eliminarlos.
- `syv-pj/` es la especificación: read-only salvo orden explícita.
