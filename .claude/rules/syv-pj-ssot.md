# `syv-pj` SSOT & Public Release Scope

- **`API.md` Is Read-Only (`docs/adr/adr-003-api-md-read-only.md`):** `API.md` is a symlink to `../syv-pj/API.md`. Never edit, move, or rewrite `API.md` or anything under `../syv-pj/` from tasks in this repo. Contract changes must be proposed explicitly to the user to land in `syv-pj`.
- **Catalog via Submodule (`docs/adr/adr-008-resources-via-syv-pj-submodule.md`):** `resources/` lives in the `vendor/syv-pj` git submodule (`vendor/syv-pj/resources`). Never add a local `resources/` folder in this repo. Override path only via `KDX_RESOURCES_PATH`.
- **First Public Release Scope:** Target the two game armies compatible with `kodexArg/cadena-de-mando` — Confederación (`fuerzas_armadas`) and Ejército Rojo (`ejercito_rojo`), 16 units per squad (32 characters total) for batch generation, simulation, and aesthetic rule tuning.
