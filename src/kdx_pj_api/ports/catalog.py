"""The catalog port — read access to configuration (resources/).

Every quantitative rule (weights, tables, quotas, name deposits, tag catalogs)
lives in `resources/` as data, not code (ADR-006). The pipeline and the /meta
routes read through this port; the file adapter is the only thing that knows
where the files are.

Vault: #syv/tags #syv/pj/model · [[sistema-tags]] [[MODEL]]
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class CatalogProvider(Protocol):
    """Read-only view over factions, ranks, rules, tag catalogs and name deposits."""

    def facciones(self) -> list[dict]:
        """Canonical factions (served by GET /meta/facciones)."""

    def subfacciones(self) -> list[dict]:
        """Subfactions; each declares its `faccion_padre`."""

    def rangos(self) -> list[dict]:
        """Ranks with their deterministic attribute table and cultural role."""

    def roles(self) -> dict:
        """Operative-role pools keyed by faction or subfaction slug (phase 1)."""

    def reglas(self) -> dict:
        """Cross-cutting rules: weights, quotas, age ranges, deterministic maps."""

    def categoria(self, categoria: str) -> list[dict]:
        """Tag-catalog entries for one category (served by GET /meta/{categoria})."""

    def nombres(self, genero: str) -> list[tuple[str, str | None]]:
        """Name deposit `(nombre, apodo)` pairs for a gender."""

    def apellidos(self) -> list[str]:
        """Surname deposit."""
