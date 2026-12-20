# Changelog

## [Unreleased]

- group: piezas-vestuario
  priority: medium
  changes:
    - chore(submodule): `vendor/syv-pj` a `bd6e0bf` — barba Larga, bigote Tupido, peinados Muy largo y Media melena despeinada; Líder Rojo con las tres piezas
    - test: Líder con Larga/Tupido/Muy largo y piezas nuevas nunca fuera de su regla; regresión de 40 semillas × 32 puestos contra `main`: cambian el Líder y el peinado de 65/1280 (5 %, por el peso mínimo que `autorizados.gd` exige a los peinados nuevos), nada más; 443 passed, 5 xfailed (Tuf)
- group: vello-pelirrojos
  priority: medium
  changes:
    - feat(uniforme): `apply_vello` da barba y bigote a las mujeres de un ejército con `vello_chica` (Ejército Rojo, 1 %), con azar propio; también en `GET /aspecto` si no se fijan
    - feat(fenotipo): la fase usa `fenotipo_pelo_por_faccion` para las pieles que la facción nombra (Confederación con pelirrojos sobre la media)
    - test: `test_vello_pelirrojos.py` (reglas 1–5) y `test_fenotipo` por ejército; regresión de 40 semillas × 32 puestos contra `main`: solo cambian barba, bigote, peinado del Líder y pelo de la Confederación; 442 passed, 5 xfailed (en Tuf); submódulo a `32a8e2f`
- group: especialidad-guion-bajo
  priority: low
  changes:
    - chore(submodule): `vendor/syv-pj` a `2e00e0f` — tags de especialidad con guion bajo, iguales a su slug; sin migración (ningún canonizado los llevaba)
    - test: `/meta/especialidad` exige slug = tag y ningún guion
- group: latencia-meta
  priority: medium
  changes:
    - perf(d1): el esquema se crea una vez por isolate (antes, 3 `CREATE TABLE` por request, ~450 ms); `/personajes` lanza sus dos consultas en paralelo; la guardia de Access cachea la clave importada
    - feat(telemetría): `Server-Timing` con `app`, `d1` (tiempo y cantidad de consultas) y `acceso` (`personajes/telemetry.py`)
    - fix(meta): `/meta/especialidad` (con filtro `/meta/especialidad/<sub>`) y `/meta/ascendencia` devolvían `[]` porque `FileCatalog.categoria` no las conectaba; `nombre` en `/meta/uniforme/paletas`
    - test: 418 passed, 5 xfailed; submódulo a `e90bac3`
- group: rango-patriota
  priority: high
  changes:
    - chore(submodule): `vendor/syv-pj` con el slug `patriota` en el rango de entrada y el puesto 12 del Ejército Rojo (tag `rango/patriota`)
    - feat(migración): `worker/migrate_slug.py` genera SQL idempotente para renombrar una palabra en `characters`, `squads` y `seed_index.rango` (la palabra vieja va por argumento, no en el repo), con test sobre SQLite
- group: nombres-723180c
  priority: low
  changes:
    - chore(submodule): `vendor/syv-pj` a `723180c` — «Soldado Confederado» pasa a «Fusilero» y el rango de entrada del Ejército Rojo a «Patriota», con los mismos slugs; sin migrar D1 (las escuadras guardadas conservan su copia del nombre)
    - test: `test_nombres_puestos.py`; 411 passed, 5 xfailed
- group: pieles-paletas
  priority: medium
  changes:
    - feat(meta): `GET /meta/uniforme/paletas` con `telas`, `pelo_colores` y `pieles` desde el SSOT; las pieles (en `pasos.md`) entran en `rules_digest` y en la huella
    - test: `test_paletas.py`; 408 passed, 5 xfailed; submódulo a `4c1ff28`
- group: huella
  priority: medium
  changes:
    - feat(plantel): `huella` por entrada y del plantel completo (API.md «Huella»), sobre lo servido y `rules_digest` (uniforme + cadena_de_mando); sin otros cambios de forma
    - test: `test_huella.py` (definición, estabilidad, cambio por dato y por reglas, plantel vacío); 405 passed, 5 xfailed; submódulo a `6b3689a`
- group: pelirrojo
  priority: medium
  changes:
    - fix(aspecto): el color de pelo se traduce con `pelo_colores` del SSOT (`hair_colors`); `pelo/pelirrojo` exporta el índice 6 en `aspecto.color_pelo` y `barraca_syv_pj`
    - test: todo color de pelo que sortea el fenotipo tiene índice de Godot; 400 passed, 5 xfailed; submódulo a `c43a1aa`
- group: facetas-aspecto
  priority: high
  changes:
    - feat(personajes): `GET /personajes` con `facetas` (ejército, puesto, rango, piel, pelo, cabeza, torso, pantalón, escuadra), alias de filtro, `q` y `cursor` (`api/listado.py`)
    - feat(aspecto): derivado `aspecto` en cada ficha (valores de Godot, lo mismo que barraca) y `GET /aspecto` con piezas fijas (`uniforme.decide(..., fixed)`, reintenta semillas derivadas, 409 si es incompatible)
    - test: 398 passed, 5 xfailed; submódulo `vendor/syv-pj` a `871429a`
- group: escuadras-uniforme
  priority: critical
  changes:
    - feat(uniforme): port de `decidir.gd` sobre el SSOT `vendor/syv-pj/resources/uniforme/` (`domain/uniforme.py`); las hojas de Rojo y Confederación se visten tras el Planner con tags `uniforme/<paso>/<slug>` en lugar de `equipo/vestidura/*`; `barraca_syv_pj` lleva el `uniforme` completo y `pelo.peinado`
    - feat(escuadras): `SquadRepository` (memory, sqlite, d1, tabla `squads`), `/escuadras`, `/escuadra/{slug}` (asignación con 409 y motivo, una persona en una sola escuadra, canonización que congela) y `/ejercitos`; `GET /plantel?canonizado=1` sale de la escuadra canonizada más reciente de cada ejército
    - feat(personajes): `GET /personajes` paginado y filtrable (`domain/filtro.py`, el mismo vocabulario que las restricciones); `POST /canonizar` en lote (hasta 100)
    - feat(retrato): `PortraitStore` (memory, files, R2 `syv-pj-retratos`) con `PUT`/`GET /personaje/{slug}/retrato` y campo `retrato`
    - chore(migración): `worker/migrate_uniforme.py` (determinista, idempotente, con test) vistió los 32 canonizados previos de D1; respaldo previo en `~/.local/state/syv/`
    - docs(adr): ADR-010; submódulo `vendor/syv-pj` a `30e9154`; 389 passed, 5 xfailed
- group: plantel-canonizado
  priority: high
  changes:
    - feat(plantel): `GET /plantel?canonizado=1` devuelve el plantel canonizado de Cadena de Mando en `barraca_syv_pj` (un titular por `numero`, gana `canonizado_en` más reciente, `identidad.slug` lleno); `formato=hoja` devuelve las hojas `personaje` completas, canonizables tal cual con `POST /canonizar`
    - feat(plantel): cada hoja del plantel porta `cadena_de_mando/<numero>`, la vestidura de su escuadra como `equipo/vestidura/*` y `extras.semilla`; la exportación a Godot sale solo de la hoja (salida `barraca` idéntica byte a byte para las mismas semillas)
    - feat(storage): `CharacterRepository.tagged(categoria)` en memory, sqlite y d1 (`json_each` sobre `tags`)
    - feat(personaje): la ficha expone `identidad.rol` (nombre del rango) y `apariencia {rostro, figura, presencia}` (null hasta que la prosa la genere), como pide MODEL.md
    - test: 346 passed, 5 xfailed; submódulo `vendor/syv-pj` al contrato nuevo
- group: comfy-workflow-canonical-zit-stack
  priority: high
  commit: pending
  changes:
    - fix(generation/comfy_workflow): stack corregido al canónico Z-Image Turbo probado en vivo (2026-07-11) — CLIPLoader `lumina2`, VAE `ae.safetensors`, `EmptySD3LatentImage` 704x960, KSampler `res_multistep/simple`, nodo `ModelSamplingAuraFlow` (shift 3.0) tras la cadena de LoRAs; el combo previo `qwen_image`/`qwen_image_vae` validaba contra /object_info pero crasheaba en VAEDecode (latente 5-dim esperado vs 4-dim)
    - test(domain): test_canonical_zimage_turbo_stack pinnea el stack y el cableado del shift node (TDD: rojo primero); 307 tests verdes
    - docs: baseline E2E versionado en syv-image-generation/workflows/syv-pj-api-baseline-zit.json; plan maestro nuevo en docs/plan-implementacion-sistema-creacion-personajes.md
- group: resources-via-submodule
  priority: critical
  commit: 128e3ac
  changes:
    - refactor(catalog): `resources/` eliminado localmente; ahora se consume vía **git submodule** `vendor/syv-pj` (SSOT de datos del universo en syv-pj)
    - feat(adr): ADR-008 nuevo — `resources/` externalizado a syv-pj, single source of truth para catálogos, rangos, roles, facciones, subfacciones, nombres, personajes
    - docs(AGENTS.md): nota prominente tras clonar — `git submodule update --init --recursive` obligatorio para que el loader encuentre datos
    - refactor(adapters/catalog): loader `files.py` repunteado a `vendor/syv-pj/resources`, path overridable con env `KDX_RESOURCES_PATH`
    - fix(adapters/catalog): loader ignora notas meta `_*.md` (MOCs de Obsidian co-ubicados) para no cargarlas como datos
    - test: 56 tests verdes; no hay shims de compatibilidad; schema de catalogo intacta
- group: attributes-refactor-cuerpo-mente-alma
  priority: critical
  commit: c804713
  changes:
    - refactor(src/domain): atributos fis/tac/men → cuerpo/mente/alma en entities; derived (fatiga=cuerpo+alma, moral=alma) en phase atributos
    - refactor(src/contracts): Pydantic models migrados (AttributeSet con cuerpo, mente, alma); serializers actualizados
    - refactor(src/services): fase de atributos actualizada con nuevas derivadas y mecanismo de condicion en efectos
    - refactor(src/meta): catalogo de aspectos retargetizado (4 aspectos nuevos: tactico, religioso, tecnico, primeros_auxilios)
    - refactor(resources/rangos): 20 archivos atributos_base migrados con rúbrica de alma (líderes/clero alto, rasos bajo)
    - refactor(resources/catalogos/aspecto): 9 aspectos retargetized (attr.fisico→cuerpo, tactico→mente, mental→alma); condicion en efectos
    - refactor(resources/personajes): 34 fichas de ejemplo migradas (atributos renombrados, alma alineada con rango); caso especial yair-conuecar-pandillero (cuerpo 3 / mente 2 / alma 3 + aspecto tactico)
    - test: 56 tests green; sin shims de compatibilidad
- group: example-troops-ejercito-rojo
  priority: medium
  commit: 5a93991
  changes:
    - feat(resources/personajes): 29 fichas de ejemplo añadidas — Ejército Rojo (resistencia_subterranea + 1 puntero aliado): comandante, 4 pandilleros, 7 barrabravas, 2 camaradas espías; escuadra militar urbana (fuerzas_armadas, sin heavy gunner): 11 efectivos; + 2 iniciados inquisidores y 1 capellán de batalla (iglesia/inquisición)
    - feat(personajes): formato extendido con atributos (fis/tac/men) y subfaccion; tags sistema-tags con banner lealtad.ejercito_rojo / lealtad.confederacion; equipo coherente al rol (barrabravas desarmados + instrumentos huérfanos, capellán médico sin arma, inquisidores con arma consagrada)
    - note: "Ejército Rojo" mapeado a resistencia_subterranea (no es facción canónica literal en syv-docs); identidad en prosa/aliases + tag orphan lealtad.ejercito_rojo
- group: phase-7-equipment-and-role-training
  priority: high
  commit: 9e3f7ae
  changes:
    - feat(generation/equipo): thematic eligibility gate across all axes (arma · kit · vestidura); items with sesgo_faccion/sesgo_rol now drawable only by matching character membership; generic firearms gated to combat/militarized roles; every kit subcategoria (utilitario · herramienta · ritual · medico · insignia) reachable
    - feat(reglas): entrenamiento_base_por_rango per-rango baselines (80+ units now trained, up from 3/80); habilidad_por_rol mapped to 5 real skills by exact rol slug
    - fix(catalogos/equipo): sesgo_faccion/sesgo_rol routing added to ~30 thematic items (ritual · herramienta · medico · insignia); phantom factions corrected (uniforme_linea confederados → fuerzas_armadas, uniforme_rojo ejercito_rojo → resistencia_subterranea)
    - refactor(resources/personajes): curated 16 examples down to 5 stereotyped anchors (severo · yara · cosme · iracema · luisa); migrated tags to sistema-tags game-tag form
    - test: phase coherence + reproducibility; 56 tests passing
- group: catalog-markdown-migration
  priority: high
  commit: e05a4b5
  changes:
    - refactor(resources): resources/catalogos migrated from single YAML-list files to per-entity markdown with frontmatter in subfolders (aspectos, entrenamientos, habilidades, rasgos, equipos)
    - refactor(catalog): FileCatalog adapter now parses markdown frontmatter from categoria folders, body preserved as descripcion
    - chore(resources): YAML list files removed, markdown-per-entity pattern enforced across catalogs
    - test: 43 tests passing, all contracts green
- group: rules-and-catalog-markdown
  priority: high
  commit: dad39d1
  changes:
    - refactor(resources): resources/reglas.yaml → per-key markdown leaves under resources/reglas/<clave>.md (frontmatter: clave, valor)
    - refactor(resources): resources/nombres_{mujeres,varones}.yaml introduced; schema: entries with weighted apodos_patrones
    - refactor(catalog): FileCatalog.roles() reads resources/roles/<pool>/*.md grouped by pool; reglas() reads resources/reglas/*.md; nombres(genero) reads new YAML deposits
    - chore(resources): removed old resources/nombres/nombres_{f,m}.txt
- group: age-and-name-generation
  priority: high
  commit: 7aae22b
  changes:
    - feat(generation/edad): truncated bell-curve age drawing (mediana/desvio from reglas) instead of uniform; rng.gaussian_int added
    - feat(generation/nombre): apodo now drawn weighted over apodos_patrones with pattern ejemplo
    - test: 43 tests green; SQLite catalog seed verified (20 facciones, 11 subfacciones)

## Released

(none yet)
