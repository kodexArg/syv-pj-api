"""File-backed `CatalogProvider` — reads configuration from resources/.

YAML for structured config (factions, ranks, roles, rules, tag catalogs), plain
text for the name deposits (`Nombre|Apodo` per line). No JSON (AGENTS.md). Loaded
once and cached; the files are data, not code (ADR-006).

Vault: #syv/tags · [[sistema-tags]]
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

# repo-root/resources — files.py is at src/kdx_pj_api/adapters/catalog/files.py
_DEFAULT_RESOURCES = Path(__file__).resolve().parents[4] / "resources"

# Top categories that resolve to a single catalog YAML file under resources/catalogos/.
_CATALOG_FILES = {"aspecto", "habilidad", "entrenamiento", "equipo", "rasgo"}


class FileCatalog:
    """Loads `resources/` once and serves it through the catalog port."""

    def __init__(self, base: Path | None = None) -> None:
        self.base = base or _DEFAULT_RESOURCES

    @lru_cache(maxsize=None)
    def _yaml(self, relative: str):
        return yaml.safe_load((self.base / relative).read_text(encoding="utf-8"))

    def facciones(self) -> list[dict]:
        return self._yaml("facciones.yaml")

    def subfacciones(self) -> list[dict]:
        return self._yaml("subfacciones.yaml")

    def rangos(self) -> list[dict]:
        return self._yaml("rangos.yaml")

    def roles(self) -> dict:
        return self._yaml("roles.yaml")

    def reglas(self) -> dict:
        return self._yaml("reglas.yaml")

    def categoria(self, categoria: str) -> list[dict]:
        if categoria in _CATALOG_FILES:
            return self._yaml(f"catalogos/{categoria}.yaml")
        if categoria == "subfaccion":
            return self.subfacciones()
        if categoria == "faccion":
            return self.facciones()
        # Open catalog: an unknown category simply has no curated entries yet.
        return []

    @lru_cache(maxsize=None)
    def nombres(self, genero: str) -> list[tuple[str, str | None]]:
        archivo = "nombres_f.txt" if genero == "femenino" else "nombres_m.txt"
        pares: list[tuple[str, str | None]] = []
        for linea in (self.base / "nombres" / archivo).read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if not linea:
                continue
            nombre, _, apodo = linea.partition("|")
            pares.append((nombre.strip(), apodo.strip() or None))
        return pares

    @lru_cache(maxsize=None)
    def apellidos(self) -> list[str]:
        texto = (self.base / "nombres" / "apellidos.txt").read_text(encoding="utf-8")
        return [line.strip() for line in texto.splitlines() if line.strip()]
