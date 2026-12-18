# Architecture & Engineering Rules

- **Stack (`docs/adr/adr-001-stack-fastapi-uv-async.md`):** FastAPI + Pydantic on Python >=3.13, `async`-first handlers and I/O ports. Manage dependencies exclusively with `uv` (`uv add`, `uv run`, `uv sync`) — never `pip`.
- **Ports & Adapters (`docs/adr/adr-006-package-structure-ports-adapters.md`):**
  - `domain/` depends only on the Python standard library (zero FastAPI, DB, or LLM imports).
  - `generation/` runs an 8-phase pipeline in `Planner` (`planner.py`): 7 synchronous phases (18 resolvers) + 1 async seam (`phase_8` behind `ProseProvider`).
  - `ports/` defines the 6 boundaries (`CatalogProvider`, `CharacterRepository`, `SquadRepository`, `PortraitStore`, `ProseProvider`, `ImagePromptProvider`).
  - `adapters/` holds concrete implementations (`catalog/files.py`, `storage/{memory,sqlite,d1}.py`, `portraits/{memory,files,r2}.py`, `prose/stub.py`, `image_prompt/{stub,workers_ai}.py`); dependency wiring lives only in `api/deps.py`.
- **Language Split (`docs/adr/adr-004-english-code-spanish-contract.md`):** Strict English in Python identifiers, docstrings, comments, and tests; verbatim Rioplatense `snake_case_castellano` for HTTP routes, query params, and JSON fields from `API.md`.
- **TDD Contract-First (`docs/adr/adr-002-tdd-contract-first.md`):** Every HTTP endpoint starts from a failing contract test derived from `API.md` (routes, `404`/`409` status codes, and exact Spanish field names).
- **Curated Data Format:** Store curated data, catalogs, and prompts as `*.yaml` or `*.md` (frontmatter); never introduce `*.json` for hand-edited data. JSON is allowed only at HTTP/DB transport boundaries.
- **Short Unambiguous Slugs:** Use the shortest tag slug that remains unique within its category (`aspecto.tirador`, not `aspecto.tirador_experto`); split or avoid compound multi-idea slugs.
