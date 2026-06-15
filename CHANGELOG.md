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

## Released

(none yet)
