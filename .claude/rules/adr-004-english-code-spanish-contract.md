# ADR-004: Inglés en el código, contrato en castellano

**Estado:** aceptado · **Fecha:** 2026-06-14

**Decisión:** el **código** va en **inglés estricto**; la **superficie HTTP**
reproduce _verbatim_ el contrato de [`API.md`](../../API.md), que está en
`snake_case_castellano` (castellano rioplatense).

**Razón:** es una API — el estándar de industria es código en inglés
(mantenible, idiomático). Pero el contrato público es la SSOT en castellano y
**no se traduce**: traducirlo rompería a todos los clientes y divergiría de
`syv-pj`.

## Regla

- **Inglés:** identificadores, funciones, clases, comentarios, docstrings,
  nombres de tests y mensajes de error internos.
- **Castellano _verbatim_ desde `API.md`:** rutas (`/personaje`, `/canonizar`,
  `/meta/facciones`) y nombres de campos de request/response (`identidad.slug`,
  `atributos.fis`, `metadatos.canonizado_en`, `historial`).
- El mapeo dominio↔inglés ↔ contrato-castellano vive en la capa de borde; usar
  `alias`/`serialization_alias` de Pydantic si el modelo interno difiere del
  nombre del contrato. El JSON expuesto **siempre** usa los nombres del contrato.

✓ `class Character(BaseModel): identity: Identity = Field(alias="identidad")`
✓ ruta `@app.get("/personaje")`
✗ ruta `@app.get("/character")` · ✗ campo de respuesta `metadata.canonized_at`
