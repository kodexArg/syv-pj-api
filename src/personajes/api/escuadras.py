"""Squads and armies (API.md §6, MODEL.md §4–§5).

A squad is built as a draft, filled with canonical characters under its constraints,
and canonized (frozen). An army is the fixed `cadena_de_mando` catalog entry; its
roster comes from its latest canonized squad.

"""

from __future__ import annotations

from ..domain import filtro
from ..domain.entities import Character, Metadata, Post, Squad
from ..ports.catalog import CatalogProvider
from ..ports.storage import CharacterRepository, SquadRepository
from ..util import new_plate, now_iso

MAX_POSTS = 16


class SquadNotFound(Exception):
    """404."""


class SquadConflict(Exception):
    """409 — the message is the contract `detail`."""


class SquadInvalid(Exception):
    """422 — the message is the contract `detail`."""


def armies(catalog: CatalogProvider) -> list[dict]:
    return list(catalog.reglas()["cadena_de_mando"]["ejercitos"])


def army(catalog: CatalogProvider, slug: str) -> dict | None:
    return next((a for a in armies(catalog) if a["slug"] == slug), None)


def _posts_from(raw: list[dict]) -> list[Post]:
    posts = [
        Post(
            order=int(p["orden"]),
            name=p.get("nombre") or f"Puesto {p['orden']}",
            rank=p.get("rango"),
            specialty=p.get("especialidad"),
            constraints=dict(p.get("restricciones") or {}),
            character=p.get("personaje"),
        )
        for p in raw
    ]
    orders = [p.order for p in posts]
    if not 1 <= len(posts) <= MAX_POSTS:
        raise SquadInvalid(f"una escuadra tiene entre 1 y {MAX_POSTS} puestos")
    if len(set(orders)) != len(orders) or not all(1 <= o <= MAX_POSTS for o in orders):
        raise SquadInvalid("cada puesto necesita un orden único entre 1 y 16")
    return sorted(posts, key=lambda p: p.order)


def _check_filters(*filters: dict) -> None:
    for f in filters:
        unknown = set(f or {}) - set(filtro.KEYS)
        if unknown:
            raise SquadInvalid(f"filtro con claves desconocidas: {sorted(unknown)}")


def template_posts(catalog: CatalogProvider, template: str) -> list[dict]:
    """The posts of a squad template (`resources/escuadras/<slug>.md`), expanded by `cantidad`."""
    escuadra = next((e for e in catalog.categoria("escuadra") if e.get("slug") == template), None)
    if escuadra is None:
        raise SquadNotFound(f"escuadra tipo desconocida: {template}")
    posts: list[dict] = []
    for puesto in escuadra["puestos"]:
        for i in range(puesto.get("cantidad", 1)):
            posts.append(
                {
                    "orden": puesto["orden"] + i,
                    "nombre": puesto["nombre"],
                    "rango": puesto.get("rango"),
                    "especialidad": puesto.get("especialidad"),
                }
            )
    return posts


def _army_for_template(catalog: CatalogProvider, template: str) -> str | None:
    escuadra = next((e for e in catalog.categoria("escuadra") if e.get("slug") == template), {})
    match = next((a for a in armies(catalog) if a["faccion"] == escuadra.get("faccion")), None)
    return match["slug"] if match else None


def post_failure(catalog: CatalogProvider, squad: Squad, post: Post, character: Character) -> str | None:
    """Why `character` cannot fill `post` (MODEL.md §4.2), or None."""
    reason = filtro.failure(character, squad.constraints)
    if reason:
        return f"no cumple las restricciones de la escuadra: {reason}"
    the_army = army(catalog, squad.army) or {}
    own = {"faccion": the_army.get("faccion")}
    if post.rank:
        own["rango"] = post.rank
    if post.specialty:
        own["tags"] = [post.specialty]
    reason = filtro.failure(character, filtro.merge(own, post.constraints))
    if reason:
        return f"no cumple las restricciones del puesto {post.order}: {reason}"
    return None


class SquadService:
    def __init__(self, catalog: CatalogProvider, characters: CharacterRepository, squads: SquadRepository) -> None:
        self.catalog = catalog
        self.characters = characters
        self.squads = squads

    async def _load(self, slug: str) -> Squad:
        squad = await self.squads.get_squad(slug)
        if squad is None:
            raise SquadNotFound("escuadra no encontrada")
        return squad

    async def _draft(self, slug: str) -> Squad:
        squad = await self._load(slug)
        if squad.metadata.canonizado_en:
            raise SquadConflict("la escuadra está canonizada")
        return squad

    async def assigned(self, exclude: str | None = None) -> dict[str, str]:
        """`{character slug: squad slug}` over every squad (but `exclude`)."""
        out: dict[str, str] = {}
        for squad in await self.squads.squads():
            if squad.slug == exclude:
                continue
            for post in squad.posts:
                if post.character:
                    out[post.character] = squad.slug
        return out

    async def _validate_assignments(self, squad: Squad) -> None:
        taken = await self.assigned(exclude=squad.slug)
        seen: set[str] = set()
        for post in squad.posts:
            if not post.character:
                continue
            await self._validate_one(squad, post, post.character, taken, seen)
            seen.add(post.character)

    async def _validate_one(self, squad: Squad, post: Post, slug: str, taken: dict, seen: set) -> None:
        character = await self.characters.get(slug)
        if character is None:
            raise SquadConflict(f"el personaje {slug} no existe")
        if slug in taken:
            raise SquadConflict(f"el personaje {slug} ya está en la escuadra {taken[slug]}")
        if slug in seen:
            raise SquadConflict(f"el personaje {slug} ya ocupa otro puesto de esta escuadra")
        reason = post_failure(self.catalog, squad, post, character)
        if reason:
            raise SquadConflict(reason)

    def _build(self, body: dict, slug: str, metadata: Metadata) -> Squad:
        if army(self.catalog, body.get("ejercito") or "") is None:
            raise SquadInvalid(f"ejército desconocido: {body.get('ejercito')}")
        posts = _posts_from(body.get("puestos") or [])
        _check_filters(body.get("restricciones"), *(p.constraints for p in posts))
        return Squad(
            slug=slug,
            name=body.get("nombre") or "Escuadra",
            army=body["ejercito"],
            metadata=metadata,
            constraints=dict(body.get("restricciones") or {}),
            posts=posts,
        )

    async def create(self, body: dict, template: str | None = None) -> Squad:
        body = dict(body or {})
        if template:
            body["puestos"] = template_posts(self.catalog, template)
            body.setdefault("ejercito", _army_for_template(self.catalog, template))
            body.setdefault("nombre", template)
        slug = new_plate()
        while await self.characters.has_slug(slug):
            slug = new_plate()
        now = now_iso()
        squad = self._build(body, slug, Metadata(creado_en=now, canonizado_en=None, ultima_actualizacion=now))
        await self._validate_assignments(squad)
        await self.squads.save_squad(squad)
        return squad

    async def get(self, slug: str) -> Squad:
        return await self._load(slug)

    async def replace(self, slug: str, body: dict) -> Squad:
        current = await self._draft(slug)
        current.metadata.ultima_actualizacion = now_iso()
        squad = self._build(dict(body or {}), slug, current.metadata)
        await self._validate_assignments(squad)
        await self.squads.save_squad(squad)
        return squad

    async def delete(self, slug: str) -> None:
        await self._draft(slug)
        await self.squads.delete_squad(slug)

    async def assign(self, slug: str, order: int, character: str | None) -> Squad:
        squad = await self._load(slug)
        post = next((p for p in squad.posts if p.order == order), None)
        if post is None:
            raise SquadNotFound("puesto no encontrado")
        if squad.metadata.canonizado_en:
            raise SquadConflict("la escuadra está canonizada")
        if character:
            taken = await self.assigned(exclude=squad.slug)
            seen = {p.character for p in squad.posts if p.character and p is not post}
            await self._validate_one(squad, post, character, taken, seen)
        post.character = character
        squad.metadata.ultima_actualizacion = now_iso()
        await self.squads.save_squad(squad)
        return squad

    async def canonize(self, slug: str) -> Squad:
        squad = await self._load(slug)
        if not squad.metadata.canonizado_en:
            now = now_iso()
            squad.metadata.canonizado_en = now
            squad.metadata.ultima_actualizacion = now
            await self.squads.save_squad(squad)
        return squad

    async def list(self, army_slug: str | None = None, canonized: bool | None = None) -> list[Squad]:
        out = []
        for squad in await self.squads.squads():
            if army_slug and squad.army != army_slug:
                continue
            if canonized is not None and bool(squad.metadata.canonizado_en) != canonized:
                continue
            out.append(squad)
        return sorted(out, key=_recency, reverse=True)

    async def armies(self) -> list[dict]:
        canonized = await self.list(canonized=True)
        return [
            {**a, "escuadras": [s.slug for s in canonized if s.army == a["slug"]]}
            for a in armies(self.catalog)
        ]

    async def latest_canonized(self, army_slug: str) -> Squad | None:
        squads = await self.list(army_slug=army_slug, canonized=True)
        return squads[0] if squads else None


def _recency(squad: Squad) -> tuple[str, str, str]:
    m = squad.metadata
    return (m.canonizado_en or "", m.creado_en or "", squad.slug)


def squad_to_contract(squad: Squad) -> dict:
    return {
        "slug": squad.slug,
        "nombre": squad.name,
        "ejercito": squad.army,
        "restricciones": squad.constraints,
        "puestos": [
            {
                "orden": p.order,
                "nombre": p.name,
                "rango": p.rank,
                "especialidad": p.specialty,
                "restricciones": p.constraints,
                "personaje": p.character,
            }
            for p in squad.posts
        ],
        "metadatos": {
            "creado_en": squad.metadata.creado_en,
            "canonizado_en": squad.metadata.canonizado_en,
            "ultima_actualizacion": squad.metadata.ultima_actualizacion,
        },
    }
