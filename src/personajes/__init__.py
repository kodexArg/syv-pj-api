"""syv-personajes — engine (business logic + API) for Subordinación y Valor.

Ports-and-adapters layout (see .claude/rules/adr-006). The domain core knows
nothing about FastAPI, the LLM or persistence; those live as adapters at the edge.
"""

__version__ = "0.1.0"
