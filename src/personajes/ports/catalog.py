"""The catalog port — read access to configuration (resources/).

Every quantitative rule (weights, tables, quotas, name deposits, tag catalogs)
lives in `resources/` as data, not code (ADR-006). The pipeline and the /meta
routes read through this port; the file adapter is the only thing that knows
where the files are.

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
        """Ranks with their deterministic attribute table, per faction."""

    def especialidades(self) -> dict:
        """Tactical-specialty pools keyed by faction or subfaction slug (phase 1)."""

    def reglas(self) -> dict:
        """Cross-cutting rules: weights, quotas, age ranges, deterministic maps."""

    def rules_digest(self) -> str:
        """sha256 hex of the rule files behind `aspecto` and the roster (uniform + cadena_de_mando)."""

    def uniforme(self) -> dict:
        """Cadena de Mando uniform rules: `{"pasos": <pasos.md>, "ejercitos": {nombre: <profile>}}`."""

    def categoria(self, categoria: str) -> list[dict]:
        """Tag-catalog entries for one category (served by GET /meta/{categoria})."""

    def nombres(self, genero: str) -> list[dict]:
        """Name deposit for a gender. Each entry is a dict:

        `{"nombre": str,
          "apodos_patrones": [{"sufijo": str, "peso": float, "ejemplo": str}, ...]}`

        `apodos_patrones` weights sum to 1.0; an empty list means the name offers
        no nickname. The `nombre` phase draws one pattern weighted by `peso` and
        keeps its `ejemplo`. Consumed by the `nombre` phase.
        """

    def apellidos(self) -> list[str]:
        """Surname deposit."""
