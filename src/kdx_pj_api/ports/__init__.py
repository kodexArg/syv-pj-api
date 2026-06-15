"""Ports (interfaces) the domain depends on. Adapters implement them at the edge.

The dependency points inward: `domain/` and `generation/` import these Protocols,
never a concrete FastAPI / LLM / DB client (ADR-006).
"""
