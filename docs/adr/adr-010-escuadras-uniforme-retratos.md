# ADR-010: Squads, the uniform SSOT port and R2 portraits

**Status:** accepted · **Date:** 2026-12-18

**Decision:** the engine gains three things the `syv-pj` contract now requires
(syv-pj `30e9154`): persistent **squads**, the **Cadena de Mando uniform draw** ported
from the game's rules, and **portraits** stored in Cloudflare **R2**.

## What was built

- **Uniform (`domain/uniforme.py`, `generation/uniforme.py`).** A stdlib port of the
  game's `decidir.gd` over `vendor/syv-pj/resources/uniforme/` (the SSOT; the game
  generates its GDScript from the same YAML). Every sheet of the two game armies is
  dressed after the Planner, with its own derived seed (`<seed>:uniforme`); the
  decision is stored as `uniforme/<paso>/<slug>` tags and replaces the drawn
  `equipo/vestidura/*`. Draws are not bit-identical to Godot (different RNG): the
  API exports the whole decision in `barraca_syv_pj` so the game applies it.
- **Squads.** New `SquadRepository` port (`ports/storage.py`), implemented by the
  same storage adapters (memory, sqlite, d1) over a `squads(slug, data)` JSON-blob
  table; `api/escuadras.py` holds validation (MODEL.md §4.2), assignment and
  canonization. The canonized roster (`GET /plantel?canonizado=1`) comes from each
  army's latest canonized squad and falls back to `cadena_de_mando/<n>` tags.
- **Listing.** `GET /personajes` filters in the service over `CharacterRepository.all()`
  with the shared `domain/filtro.py`. Fine at hundreds to a few thousand sheets; past
  that, push filters into SQL (`json_extract`/`json_each`) behind the same port.
- **Portraits.** New `PortraitStore` port with three adapters: in-memory (tests),
  files (`KDX_RETRATOS_DIR`, local dev) and R2 (`env.RETRATOS`, bucket
  `syv-pj-retratos`, keys `retratos/<slug>`), picked per request in `api/deps.py`.

## Consequences

- Six ports now: `CatalogProvider`, `CharacterRepository`, `SquadRepository`,
  `PortraitStore`, `ProseProvider`, `ImagePromptProvider`.
- Army sheets change shape (uniform tags instead of `equipo/vestidura/*`); sheets of
  other factions are untouched.
