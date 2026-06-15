# ADR-003: `API.md` is read-only from this repo

**Status:** accepted · **Date:** 2026-06-14

**Decision:** [`API.md`](../../API.md) is a **symlink** to `../syv-pj/API.md`, the
SSOT of the contract. From `syv-personajes` it is **strictly read-only**. The same
restriction covers any target inside `../syv-pj/` (`MODEL.md`, `docs/*`).

**Rationale:** the source of truth lives in `syv-pj`. Editing through the symlink
writes into the SSOT and corrupts it silently. The spec↔implementation split only
holds if the implementation never touches the spec.

## Rule (agent restriction)

- **NEVER** edit, move, rename, or rewrite `API.md`, its real target
  `../syv-pj/API.md`, or any file under `../syv-pj/` from a task in this repo. No
  `Write`/`Edit` on the symlink path either.
- **If the contract needs to change, STOP and explicitly ASK THE USER to change the
  original contract in `syv-pj` (`API.md`).** Clearly state which route/field/rule
  must change and why, then wait for the user's explicit instruction. The change is
  made in `syv-pj`, by the user's order — **never unilaterally from here, and never
  worked around silently.**
- Reading `API.md` to derive tests and types is **always allowed**.

✓ `Read API.md` to write a contract test
✓ "The contract needs X, which I can't change here — do you want to update `syv-pj/API.md`?"
✗ `Edit API.md` to "adjust" a route or field from syv-personajes
✗ silently coding around a contract gap instead of asking the user
