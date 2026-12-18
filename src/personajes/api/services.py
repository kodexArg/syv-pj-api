"""Application services orchestrating domain + ports for the routers.

Generation (with tag filtering and the 409 inviable case), canonization (with
seed idempotency), event application, and unique encounter plates.

"""

from __future__ import annotations

from ..domain import filtro
from ..domain.entities import Appearance, Attributes, Character, Identity, Metadata, Milestone
from ..domain.tags import category_of, dedupe_last_wins, slug_of, with_category
from ..generation.pipeline import generate_character
from ..ports.catalog import CatalogProvider
from ..ports.prose import ProseProvider
from ..ports.storage import CharacterRepository
from ..util import new_plate, now_iso
from .contracts.hito import HitoIn
from .contracts.personaje import PersonajeIn

# Categories that cannot be requested on a fresh ephemeral (campaign-earned states).
_CAMPAIGN_ONLY = {"salud", "moral", "mental"}


class InviableTags(Exception):
    """The requested tag combination cannot be satisfied — surfaces as HTTP 409."""


class EjemploInmutable(Exception):
    """Mutation attempted on an immutable example character — surfaces as HTTP 409."""


_PINNED_CATEGORIES = ("subfaccion", "especialidad")


def _resolve_required_tags(
    required: list[str], faccion: str | None, rango: str | None
) -> tuple[str | None, str | None, dict[str, str], list[str]]:
    """Split required tags into (faccion, rango, pinned, additive) or raise InviableTags.

    `pinned` maps a phase key to the value the pipeline must use instead of drawing
    (subfaccion slug, full especialidad tag), so the draw never adds a rival tag.
    """
    seen_faccion: set[str] = set()
    seen_rango: set[str] = set()
    pinned: dict[str, str] = {}
    additive: list[str] = []

    for tag in required:
        cat, slug = category_of(tag), slug_of(tag)
        if cat in _CAMPAIGN_ONLY:
            raise InviableTags(f"{tag}: estado de campaña, no disponible al generar")
        if cat == "estado" and slug != "disponible":
            raise InviableTags(f"{tag}: un efímero solo nace con estado.disponible")
        if cat == "faccion":
            seen_faccion.add(slug)
        elif cat == "rango":
            seen_rango.add(slug)
        elif cat in _PINNED_CATEGORIES:
            value = slug if cat == "subfaccion" else tag
            if pinned.get(cat, value) != value:
                raise InviableTags(f"{cat} exigida en conflicto")
            pinned[cat] = value
        else:
            additive.append(tag)

    if len(seen_faccion) > 1 or len(seen_rango) > 1:
        raise InviableTags("facción/rango exigidos en conflicto")

    if seen_faccion:
        only = next(iter(seen_faccion))
        if faccion and faccion != only:
            raise InviableTags("facción exigida distinta del parámetro faccion")
        faccion = only
    if seen_rango:
        only = next(iter(seen_rango))
        if rango and rango != only:
            raise InviableTags("rango exigido distinto del parámetro rango")
        rango = only

    return faccion, rango, pinned, additive


async def generate_ephemeral(
    *,
    catalog: CatalogProvider,
    prose: ProseProvider,
    faccion: str | None = None,
    rango: str | None = None,
    semilla: str | None = None,
    required_tags: list[str] | None = None,
    metadatos: dict | None = None,
) -> Character:
    """Run the pipeline, enforce required tags, raise InviableTags on conflict."""
    required = required_tags or []
    faccion, rango, pinned, additive = _resolve_required_tags(required, faccion, rango)

    character, semilla_usada = await generate_character(
        catalog=catalog,
        prose_provider=prose,
        parametros=pinned,
        faccion=faccion,
        rango=rango,
        semilla=semilla,
        metadatos=metadatos,
    )

    # Enforce additive required tags that the draw did not already produce.
    if additive:
        character.tags = dedupe_last_wins(character.tags + additive)

    # Keep the caller's own seed available for reproducible canonization (only when
    # they provided it — we never leak a server-generated seed).
    if semilla is not None:
        character.extras = {**(character.extras or {}), "semilla": semilla_usada}

    return character


def _payload_to_character(payload: PersonajeIn) -> Character:
    meta = payload.metadatos
    now = now_iso()
    return Character(
        identity=Identity(
            name=payload.identidad.nombre,
            gender=payload.identidad.genero,
            age=payload.identidad.edad,
            slug=payload.identidad.slug,
            nickname=payload.identidad.sobrenombre,
            specialty=payload.identidad.especialidad,
            role=payload.identidad.rol,
        ),
        attributes=Attributes(cuerpo=payload.atributos.cuerpo, mente=payload.atributos.mente, alma=payload.atributos.alma),
        metadata=Metadata(
            creado_en=meta.creado_en if meta else now,
            canonizado_en=None,
            ultima_actualizacion=meta.ultima_actualizacion if meta else now,
        ),
        tags=list(payload.tags),
        story=payload.historia,
        history=[
            Milestone(
                fecha=h.fecha, tipo=h.tipo, descripcion=h.descripcion,
                actores=list(h.actores), encuentro=h.encuentro, metadata=dict(h.metadata),
            )
            for h in payload.historial
        ],
        extras=payload.extras,
        appearance=(
            Appearance(
                face=payload.apariencia.rostro,
                figure=payload.apariencia.figura,
                presence=payload.apariencia.presencia,
            )
            if payload.apariencia
            else None
        ),
    )


async def canonize(repo: CharacterRepository, payload: PersonajeIn) -> Character:
    """Persist an ephemeral as canonical. Idempotent by (semilla, faccion, rango)."""
    character = _payload_to_character(payload)

    factions = with_category(character.tags, "faccion")
    ranks = with_category(character.tags, "rango")
    faccion = slug_of(factions[-1]) if factions else None
    rango = slug_of(ranks[-1]) if ranks else None
    semilla = (character.extras or {}).get("semilla")

    if semilla:
        existing = await repo.find_by_seed(semilla, faccion, rango)
        if existing is not None:
            return existing

    slug = new_plate()
    while await repo.has_slug(slug):
        slug = new_plate()

    now = now_iso()
    character.identity.slug = slug
    character.metadata.canonizado_en = now
    character.metadata.ultima_actualizacion = now
    await repo.save(character)
    if semilla:
        await repo.remember_seed(semilla, faccion, rango, slug)
    return character


async def apply_event(repo: CharacterRepository, slug: str, hito: HitoIn) -> Character | None:
    """Append a hito and apply its effect on the live sheet. None if slug is unknown."""
    character = await repo.get(slug)
    if character is None:
        return None
    if "estado/ejemplo" in character.tags:
        raise EjemploInmutable("personaje de ejemplo inmutable")

    md = hito.metadata
    tipo = hito.tipo

    if tipo == "agregar_tag" and md.get("valor"):
        character.tags = dedupe_last_wins(character.tags + [md["valor"]])
    elif tipo == "quitar_tag" and md.get("valor"):
        character.tags = [t for t in character.tags if t != md["valor"]]
    elif tipo == "mejora_atributo" and md.get("atributo"):
        attr = md["atributo"]
        if hasattr(character.attributes, attr):
            setattr(character.attributes, attr, getattr(character.attributes, attr) + int(md.get("delta", 0)))
    elif tipo == "triple_cero" and md.get("atributo"):
        # API.md §1 says "modifica atributos según la regla del triple-cero".
        # MODEL.md and atributos.md do not define the algorithm — deferred.
        # Behaves like mejora_atributo (apply delta) until the rule is specified.
        attr = md["atributo"]
        if hasattr(character.attributes, attr):
            setattr(character.attributes, attr, getattr(character.attributes, attr) + int(md.get("delta", 0)))
    elif tipo in ("ascenso", "cambio_especialidad") and (md.get("valor") or md.get("especialidad")):
        character.identity.specialty = md.get("valor") or md.get("especialidad")
    elif tipo == "formacion_lealtad" and (md.get("ref") or md.get("valor")):
        ref = md.get("ref") or md.get("valor")
        categoria = md.get("categoria", "aliado")
        character.tags = dedupe_last_wins(character.tags + [f"{categoria}/{ref}"])
    elif tipo == "identificacion_nemesis" and (md.get("ref") or md.get("valor")):
        ref = md.get("ref") or md.get("valor")
        character.tags = dedupe_last_wins(character.tags + [f"nemesis/{ref}"])

    character.history.append(
        Milestone(
            fecha=hito.fecha or now_iso(),
            tipo=tipo,
            descripcion=hito.descripcion,
            actores=list(hito.actores),
            encuentro=hito.encuentro,
            metadata=dict(md),
        )
    )
    character.metadata.ultima_actualizacion = now_iso()
    await repo.save(character)
    return character


class EncounterPlates:
    """Hands out unique encounter plates without persisting them (API.md §5.1)."""

    def __init__(self) -> None:
        self._seen: set[str] = set()

    def nuevo(self) -> str:
        plate = new_plate()
        while plate in self._seen:
            plate = new_plate()
        self._seen.add(plate)
        return plate



LIST_MAX = 200


async def list_canonical(
    repo: CharacterRepository,
    criteria: dict,
    *,
    asignado: bool | None,
    assigned_slugs: set[str],
    pagina: int,
    por_pagina: int,
) -> dict:
    """`GET /personajes`: filter, order by `canonizado_en` (newest first) and page."""
    matches = [
        c
        for c in await repo.all()
        if filtro.failure(c, criteria) is None
        and (asignado is None or (c.identity.slug in assigned_slugs) == asignado)
    ]
    matches.sort(key=lambda c: (c.metadata.canonizado_en or "", c.identity.slug or ""), reverse=True)
    start = (pagina - 1) * por_pagina
    return {
        "total": len(matches),
        "pagina": pagina,
        "por_pagina": por_pagina,
        "personajes": matches[start : start + por_pagina],
    }
