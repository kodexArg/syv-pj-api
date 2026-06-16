"""equipo — resuelve el material del personaje: arma · kit temático · vestidura
(fase 7, equipo).

Desarmado de la fase 7. **Strategy** ⚖️ probabilística por eje, con cuota
(`equipo_cuota`) y peso `peso_sorteo` **sesgado** hacia especialidad/facción/rango: ×4 por
`sesgo_especialidad`, ×4 por `sesgo_faccion`, ×3 por `sesgo_rango`. Ese sesgo es **el
mecanismo** que mantiene la unidad coherente con su especialidad (el tirador designado
recibe el fusil largo; el recluta, una carabina gastada).

Sobre el peso actúa **una compuerta temática única** (Strategy de elegibilidad)
que rige **TODOS los ejes** — arma, kit y vestidura por igual:

- **Compuerta temática**: un item con `sesgo_faccion`/`sesgo_especialidad` no vacío es
  *temático* — solo elegible si la **membresía de facción** del personaje
  (`{facción} ∪ {subfacción}`) intersecta su `sesgo_faccion`, **o** su especialidad
  operativo está en `sesgo_especialidad`. Sin sesgo, el item es *genérico* y lo lleva
  cualquiera. Así una cadena bendita (inquisición / exorcistas), un uniforme gris
  de la DNS o una cruz arpista jamás caen en una facción ajena, en ningún eje.
- **Compuerta de especialidad (solo arma)**: un arma genérica (de fuego) solo la portan
  especialidades de combate, de jerarquía o grupos militarizados. Una especialidad no combatiente en
  una facción no militarizada solo arma si hay un arma *temática* elegible; si no,
  **no lleva arma** (la curandera no recibe un fusil de asalto).

El kit no-arma se sortea de las subcategorías alcanzables tras la compuerta
(utilitario · herramienta · ritual · medico · insignia) con el mismo sesgo, más
una vestidura 0..1 — así los rituales llegan a lo espiritual, lo médico al
sanitario, la herramienta al oficio y la insignia a lo militar, **sin fugarse**
a quien no le toca.

Vault: #syv/pj/generacion · [[generacion-procedural]] [[sistema-tags]]
"""

from __future__ import annotations

from ..builder import CharacterBuilder

CLAVE = "equipo"

# Kit subcategories drawn together (thematic, sesgo-weighted, within a small quota).
_KIT_SUBCATEGORIAS = ("utilitario", "herramienta", "ritual", "medico", "insignia")

# Militarized seam: factions/subfactions allowed to draw a generic firearm even
# when the operative specialty is not combat. Detected via faccion + subfaccion tags.
_MILITARIZED_FACCIONES = frozenset({"fuerzas_armadas"})
_MILITARIZED_SUBFACCIONES = frozenset(
    {"direccion_nacional_de_seguridad", "seguridad_urbana", "rtu", "inquisicion"}
)

# Operative-specialty prefixes that may carry a generic firearm.
_ARMED_ROLE_PREFIXES = ("especialidad/combate/", "especialidad/jerarquia/")


def _faccion_membership(builder: CharacterBuilder) -> set[str]:
    """The faction-bias membership set: the top-level faction plus the resolved
    subfaction slug. An item tagged for a subfaction (`curatores`, `sanidad`,
    `direccion_nacional_de_seguridad`) matches only its own branch; one tagged for
    the parent faction (`iglesia`) matches every branch under it."""
    membership: set[str] = set()
    if builder.faccion:
        membership.add(builder.faccion)
    if builder.subfaccion_data:
        membership.add(builder.subfaccion_data["slug"])
    return membership


def _meets_requires(entry: dict, current: set[str]) -> bool:
    requires = entry.get("requires")
    if not requires:
        return True
    require_all = requires.get("require_all", [])
    require_any = requires.get("require_any", [])
    if any(t not in current for t in require_all):
        return False
    if require_any and not any(t in current for t in require_any):
        return False
    return True


def _weight(entry: dict, builder: CharacterBuilder, membership: set[str]) -> float:
    base = float(entry.get("peso_sorteo", 1))
    if builder.especialidad and builder.especialidad in entry.get("sesgo_especialidad", []):
        base *= 4
    if membership.intersection(entry.get("sesgo_faccion", [])):
        base *= 4
    if builder.rango and builder.rango in entry.get("sesgo_rango", []):
        base *= 3
    return base


def _is_thematic(entry: dict) -> bool:
    """An item is thematic when it declares any faction or specialty bias."""
    return bool(entry.get("sesgo_faccion")) or bool(entry.get("sesgo_especialidad"))


def _matches_bias(entry: dict, builder: CharacterBuilder, membership: set[str]) -> bool:
    """The character's faction membership or operative specialty is in the item's bias
    lists."""
    if membership.intersection(entry.get("sesgo_faccion", [])):
        return True
    if builder.especialidad and builder.especialidad in entry.get("sesgo_especialidad", []):
        return True
    return False


def _passes_thematic_gate(entry: dict, builder: CharacterBuilder, membership: set[str]) -> bool:
    """The universal eligibility gate applied to every axis: a thematic item needs
    a faction/specialty match; a generic (no-sesgo) item passes for everyone."""
    return _matches_bias(entry, builder, membership) if _is_thematic(entry) else True


def _is_militarized(builder: CharacterBuilder, current: set[str]) -> bool:
    if builder.faccion in _MILITARIZED_FACCIONES:
        return True
    return any(f"subfaccion/{s}" in current for s in _MILITARIZED_SUBFACCIONES)


def _may_carry_generic_arma(builder: CharacterBuilder, current: set[str]) -> bool:
    esp = builder.especialidad or ""
    if esp.startswith(_ARMED_ROLE_PREFIXES):
        return True
    return _is_militarized(builder, current)


def _eligible(
    equipo: list[dict],
    subs: tuple[str, ...],
    builder: CharacterBuilder,
    membership: set[str],
    current: set[str],
) -> list[dict]:
    """Pool the given subcategories through the universal thematic gate (plus the
    per-item `requires` precondition). Used by kit and garment alike."""
    return [
        e for e in equipo
        if e.get("subcategoria") in subs
        and _meets_requires(e, current)
        and _passes_thematic_gate(e, builder, membership)
    ]


def _eligible_armas(
    equipo: list[dict], builder: CharacterBuilder, membership: set[str], current: set[str]
) -> list[dict]:
    """The weapon axis layers the firearm specialty-gate on top of the thematic gate:
    thematic weapons need a bias match; generic firearms additionally need a
    combat/hierarchy/militarized carrier."""
    allow_generic = _may_carry_generic_arma(builder, current)
    eligible: list[dict] = []
    for e in equipo:
        if e.get("subcategoria") != "arma" or not _meets_requires(e, current):
            continue
        if _is_thematic(e):
            if _matches_bias(e, builder, membership):
                eligible.append(e)
        elif allow_generic:
            eligible.append(e)
    return eligible


def resolver(builder: CharacterBuilder, parametros: dict, anterior: dict) -> None:
    catalog, rng = builder.catalog, builder.rng
    cuota = catalog.reglas()["equipo_cuota"]
    equipo = catalog.categoria(CLAVE)
    current = set(builder.tags)
    membership = _faccion_membership(builder)

    # Main weapon — at most one, behind the thematic + firearm specialty gates.
    armas = _eligible_armas(equipo, builder, membership, current)
    if armas:
        arma = rng.weighted_choice(armas, lambda e: _weight(e, builder, membership))
        builder.tags.append(f"{CLAVE}/arma/{arma['slug']}")

    # Thematic kit — 0..N within quota, pooled across all reachable subcategories,
    # each item already past the thematic gate so nothing leaks onto the wrong unit.
    kit = _eligible(equipo, _KIT_SUBCATEGORIAS, builder, membership, current)
    k_kit = rng.randint(*cuota["utilitario"])
    for item in rng.weighted_sample(kit, lambda e: _weight(e, builder, membership), k_kit):
        builder.tags.append(f"{CLAVE}/{item['subcategoria']}/{item['slug']}")

    # Garment — 0..1, behind the same thematic gate.
    vest = _eligible(equipo, ("vestidura",), builder, membership, current)
    if vest and rng.randint(*cuota["vestidura"]) >= 1:
        prenda = rng.weighted_choice(vest, lambda e: _weight(e, builder, membership))
        builder.tags.append(f"{CLAVE}/vestidura/{prenda['slug']}")
