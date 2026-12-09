# ADR-001: Stack — FastAPI + uv + async-first

**Status:** accepted · **Date:** 2026-06-14

**Decision:** the engine is built with **FastAPI + Pydantic** on **Python 3.13**,
managed with **`uv`**, in an **`async`-first** style (every handler is `async def`).

**Rationale:** FastAPI provides native ASGI and Pydantic validation (the contract
as code); `async`-first fits the Cloudflare Workers runtime event loop and the
future I/O (LLM via `env.AI`, storage). `uv` is faster and more reproducible than
`pip`, and it is the machine policy.

## Rule

- Manage packages and the environment **with `uv` only** (`uv add`, `uv run`,
  `uv sync`). Never `pip`, never a hand-written `requirements.txt`.
- Every endpoint and every domain I/O operation is declared `async def`.
- Do not introduce an alternative web framework or a heavy ORM without an ADR that
  supersedes this one; the domain stays framework-agnostic
  (see [ADR-004](./adr-004-english-code-spanish-contract.md)).

✓ `async def get_character(...) -> Character:` · `uv add fastapi`
✗ `def get_character(...)` (synchronous) · `pip install ...`
