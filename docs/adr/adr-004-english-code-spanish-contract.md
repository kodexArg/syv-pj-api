# ADR-004: English in the code, Spanish in the contract

**Status:** accepted · **Date:** 2026-06-14

**Decision:** the **code** is in **strict English**; the **HTTP surface**
reproduces the [`API.md`](../../API.md) contract **verbatim**, which is in
`snake_case_castellano` (Rioplatense Spanish).

**Rationale:** this is an API — the industry standard is English code (maintainable,
idiomatic). But the public contract is the SSOT in Spanish and is **not
translated**: translating it would break every client and diverge from `syv-pj`.

## Rule

- **English:** identifiers, functions, classes, comments, docstrings, test names,
  and internal error messages.
- **Spanish, verbatim from `API.md`:** routes (`/personaje`, `/canonizar`,
  `/meta/facciones`) and request/response field names (`identidad.slug`,
  `atributos.fis`, `metadatos.canonizado_en`, `historial`).
- The domain↔English ↔ contract-Spanish mapping lives in the edge layer; use
  Pydantic `alias`/`serialization_alias` when the internal model name differs from
  the contract name. The exposed JSON **always** uses the contract names.

✓ `class Character(BaseModel): identity: Identity = Field(alias="identidad")`
✓ route `@app.get("/personaje")`
✗ route `@app.get("/character")` · ✗ response field `metadata.canonized_at`
