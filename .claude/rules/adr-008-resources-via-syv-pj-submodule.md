# ADR-008: `resources/` externalized to `syv-pj`, consumed via git submodule

**Status:** accepted · **Date:** 2026-06-15

**Decision:** the configuration catalog (`resources/` — catalogs, rank ladders,
roles, factions, subfactions, name deposits, characters) **no longer lives in this
repo**. It was moved to the public [`syv-pj`](https://github.com/kodexArg/syv-pj)
repo (the spec) and is **vendored here as a git submodule** at `vendor/syv-pj`,
pinned to a `master` commit. The file catalog loader reads from
`vendor/syv-pj/resources`.

> [!note] What this changes vs ADR-006
> [ADR-006](./adr-006-package-structure-ports-adapters.md) said `resources/` is
> **configuration, not code**, loaded through the catalog adapter. That still
> holds — only the **physical location** moved. The seam is unchanged: the domain
> still depends on `ports/catalog.py`, and `adapters/catalog/files.py` is still the
> only thing that touches the files.

**Rationale:**

- **Single source of truth.** The catalog data is lore derived from `syv-pj`; it
  belongs next to the spec, not duplicated in the implementation repo. The
  submodule pins an exact commit, so builds are reproducible and the data is
  versioned at the source.
- **No HTTP coupling.** A submodule keeps the data available at file-read time
  (the loader stays synchronous, no network at startup) — preferred over fetching
  resources over HTTP.
- **Bundle-time compatibility.** Same shape as the `API.md` symlink
  ([ADR-003](./adr-003-api-md-read-only.md)): `syv-pj` is present as a sibling/
  vendored repo when bundling for the Cloudflare deploy
  ([ADR-005](./adr-005-deploy-cloudflare-python-workers.md)).

## Rule

- `resources/` is **never** re-created locally in this repo. The catalog lives only
  in `vendor/syv-pj/resources` (the submodule).
- After cloning this repo you **must** run
  `git submodule update --init --recursive`, or the loader finds no data.
- The loader default is `<repo_root>/vendor/syv-pj/resources`, overridable via the
  `KDX_RESOURCES_PATH` env var (for alternate deploy/bundle layouts). It lives in
  `adapters/catalog/files.py`; the domain and `generation/` never read files
  directly ([ADR-006](./adr-006-package-structure-ports-adapters.md)).
- The submodule contents (`vendor/syv-pj/`) are **read-only** from this repo — it
  is the `syv-pj` spec, governed by [ADR-003](./adr-003-api-md-read-only.md). To
  change a catalog, change it in `syv-pj` and bump the submodule pointer here.
- Bumping the pin: `git -C vendor/syv-pj fetch && git -C vendor/syv-pj checkout
  <commit>`, then commit the updated submodule reference in this repo.

✓ `git submodule update --init --recursive` after clone, then tests are green
✓ loader default `<repo_root>/vendor/syv-pj/resources`, `KDX_RESOURCES_PATH` override
✗ re-adding a local `resources/` directory to this repo
✗ editing files under `vendor/syv-pj/` from a task in this repo
