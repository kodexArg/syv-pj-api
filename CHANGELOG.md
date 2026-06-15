# Changelog

## [Unreleased]

- group: catalog-markdown-migration
  priority: high
  commit: bafb6b4
  changes:
    - refactor(resources): catalog migrated to markdown with YAML frontmatter per entity
    - refactor(catalog): FileCatalog adapter now parses markdown frontmatter from folders
    - chore(resources): JSON removed, YAML+Markdown standard enforced
    - feat(taxonomy): Ciudad Dársena faction probabilities and subfaction weighting

- group: phase-2-cleanup
  priority: normal
  commit: bafb6b4
  changes:
    - refactor(generation): phase_2.py deleted, identity resolvers integrated into Planner
    - refactor(pipeline): removed dead phase_2 invocation
    - chore(schema): slug hygiene in aspecto and equipo catalogs

- group: storage-seeding
  priority: normal
  commit: bafb6b4
  changes:
    - test(storage): SQLite catalog seed verified with 20 factions
    - test: 43 tests passing, contract green

## Released

(none yet)
