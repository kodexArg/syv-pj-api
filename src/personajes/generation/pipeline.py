"""Composition root for procedural generation.

Seeds the rng, builds the draft and folds the caller's parameters — then delegates
**all** phase orchestration to the `Planner`, which owns the phase order and the
single async prose seam. Returns the ephemeral `Character` plus the seed used.
Holds NO phase knowledge (the phase order lives only in `planner.py`).

"""

from __future__ import annotations

import secrets

from ..domain.entities import Character
from ..ports.catalog import CatalogProvider
from ..ports.prose import ProseProvider
from .builder import CharacterBuilder
from .planner import Planner
from .rng import PortableRng
from .uniforme import dress


async def generate_character(
    *,
    catalog: CatalogProvider,
    prose_provider: ProseProvider,
    parametros: dict | None = None,
    faccion: str | None = None,
    rango: str | None = None,
    semilla: str | None = None,
    metadatos: dict | None = None,
) -> tuple[Character, str]:
    """Run the full generation. Returns `(ephemeral_character, seed_used)`.

    `parametros` is the open `{clave: valor}` bag the Planner uses to override
    defaults; `faccion`/`rango` are convenience kwargs folded into it (the bag
    wins on conflict).
    """
    parametros = dict(parametros or {})
    if faccion is not None:
        parametros.setdefault("faccion", faccion)
    if rango is not None:
        parametros.setdefault("rango", rango)

    seed = semilla if semilla is not None else secrets.token_hex(8)
    builder = CharacterBuilder(
        rng=PortableRng(seed),
        catalog=catalog,
        metadatos=metadatos or {},
    )
    await Planner().plan(builder, parametros, prose_provider)
    character = builder.to_character()
    dress(catalog, character, seed)
    return character, seed
