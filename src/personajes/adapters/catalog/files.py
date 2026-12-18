"""File-backed `CatalogProvider` — reads configuration from resources/.

YAML for the single-file config (especialidades, rules, tag catalogs), per-entity markdown
with YAML frontmatter for the entities that double as lore references (factions,
subfactions, rank ladders), plain text for the name deposits (`Nombre|Apodo` per
line). No JSON (AGENTS.md). Loaded once and cached; the files are data, not code
(ADR-006).

"""

from __future__ import annotations

import os
import hashlib
from functools import lru_cache
from pathlib import Path

import yaml

# repo-root/vendor/syv-pj/resources — the resources catalog lives in the syv-pj
# repo, vendored here as a git submodule under vendor/ (ADR-008). files.py is at
# src/personajes/adapters/catalog/files.py, so parents[4] is the repo root.
# Overridable via KDX_RESOURCES_PATH for alternate deploy/bundle layouts.
_REPO_ROOT = Path(__file__).resolve().parents[4]
_DEFAULT_RESOURCES = Path(
    os.environ.get("KDX_RESOURCES_PATH", _REPO_ROOT / "vendor" / "syv-pj" / "resources")
)

# Tag categories whose entries live as per-entry markdown under resources/catalogos/<cat>/.
_CATALOG_FILES = {"aspecto", "habilidad", "entrenamiento", "equipo", "rasgo"}


def _frontmatter(text: str) -> dict:
    """Parse the YAML block between the first two `---` fences of a markdown file."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("markdown entity must open with a `---` frontmatter fence")
    end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    return yaml.safe_load("\n".join(lines[1:end]))


class FileCatalog:
    """Loads `resources/` once and serves it through the catalog port."""

    def __init__(self, base: Path | None = None) -> None:
        self.base = base or _DEFAULT_RESOURCES

    @lru_cache(maxsize=None)
    def _yaml(self, relative: str):
        return yaml.safe_load((self.base / relative).read_text(encoding="utf-8"))

    @lru_cache(maxsize=None)
    def _frontmatters(self, folder: str) -> tuple[dict, ...]:
        """Frontmatter of every data `*.md` under resources/<folder>, sorted by filename.

        Files whose name starts with `_` are meta notes (Obsidian MOCs/indexes),
        not catalog data, and are skipped.
        """
        paths = sorted(p for p in (self.base / folder).glob("*.md") if not p.name.startswith("_"))
        return tuple(_frontmatter(p.read_text(encoding="utf-8")) for p in paths)

    def facciones(self) -> list[dict]:
        return list(self._frontmatters("facciones"))

    def subfacciones(self) -> list[dict]:
        return list(self._frontmatters("subfacciones"))

    def rangos(self) -> list[dict]:
        # Each rangos/<faccion>.md holds that faction's ladder under `rangos:`.
        flat: list[dict] = []
        for fm in self._frontmatters("rangos"):
            flat.extend(fm["rangos"])
        return flat

    @lru_cache(maxsize=None)
    def especialidades(self) -> dict:
        # resources/especialidades/<pool>/<x>.md — one markdown per specialty, grouped by pool.
        pools: dict[str, list[dict]] = {}
        for sub in sorted((self.base / "especialidades").iterdir()):
            if sub.is_dir():
                pools[sub.name] = list(self._frontmatters(f"especialidades/{sub.name}"))
        return pools

    @lru_cache(maxsize=None)
    def reglas(self) -> dict:
        # resources/reglas/<key>.md — one markdown leaf per rule (clave/valor).
        return {fm["clave"]: fm["valor"] for fm in self._frontmatters("reglas")}

    @lru_cache(maxsize=None)
    def rules_digest(self) -> str:
        # API.md «Huella»: uniforme/*.md + reglas/cadena_de_mando.md, by file name.
        files = [*(self.base / "uniforme").glob("*.md"), self.base / "reglas" / "cadena_de_mando.md"]
        digest = hashlib.sha256()
        for path in sorted(files, key=lambda p: p.name):
            digest.update(path.read_bytes())
        return digest.hexdigest()

    @lru_cache(maxsize=None)
    def uniforme(self) -> dict:
        # resources/uniforme/: pasos.md (steps + tables) and one profile per army.
        fronts = {fm["clave"]: fm for fm in self._frontmatters("uniforme")}
        pasos = fronts.pop("uniforme_pasos")
        return {"pasos": pasos, "ejercitos": {fm["ejercito"]: fm for fm in fronts.values()}}

    def categoria(self, categoria: str) -> list[dict]:
        if categoria in _CATALOG_FILES:
            return list(self._frontmatters(f"catalogos/{categoria}"))
        if categoria == "subfaccion":
            return self.subfacciones()
        if categoria == "faccion":
            return self.facciones()
        if categoria == "escuadra":
            return list(self._frontmatters("escuadras"))
        if categoria == "especialidad":
            return [e for pool in self.especialidades().values() for e in pool]
        if categoria == "ascendencia":
            return [
                {"slug": slug, "nombre": data.get("nombre", slug), "tags": [f"ascendencia/{slug}"]}
                for slug, data in self.reglas()["fenotipo_ascendencias"].items()
            ]
        # Open catalog: an unknown category simply has no curated entries yet.
        return []

    @lru_cache(maxsize=None)
    def nombres(self, genero: str) -> list[dict]:
        # Name deposit per gender: each entry is {nombre, apodos_patrones:[{sufijo,peso,ejemplo}]}.
        archivo = "nombres_mujeres.yaml" if genero == "femenino" else "nombres_varones.yaml"
        return self._yaml(archivo)["nombres"]

    @lru_cache(maxsize=None)
    def apellidos(self) -> list[str]:
        texto = (self.base / "nombres" / "apellidos.txt").read_text(encoding="utf-8")
        return [line.strip() for line in texto.splitlines() if line.strip()]
