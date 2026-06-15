# Changelog

## [Unreleased]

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
