# ADR-002: Contract-first TDD against `API.md`

**Status:** accepted · **Date:** 2026-06-14

**Decision:** development is **contract-driven TDD**. Every endpoint starts from a
test that encodes its contract in [`API.md`](../../API.md) **before** the handler
is written.

**Rationale:** `API.md` is the SSOT of the HTTP contract. If the test asserts the
contract, the red→green cycle guarantees the implementation honors it instead of
reinventing it.

## Rule

- No handler is written without a test that **fails first** and asserts: the exact
  method and route, the status code (including the `404`/`409` cases in the
  contract), and the response shape with its `snake_case_castellano` field names
  (see [ADR-004](./adr-004-english-code-spanish-contract.md)).
- The coverage target is the **11 endpoints** in `API.md` §6.
- If a test and `API.md` disagree, **`API.md` wins** — fix the test, not the
  contract (which is also read-only: [ADR-003](./adr-003-api-md-read-only.md)).

✓ a `409` test for an infeasible `tag` combination on `GET /personaje`, before the handler
✗ implementing the handler and "adding tests" afterwards
