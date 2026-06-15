# Changelog

## [Unreleased]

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
