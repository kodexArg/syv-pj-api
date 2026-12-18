-- D1 schema for syv-personajes (ADR-009). D1 *is* SQLite, so this mirrors the
-- local sqlite adapter 1:1. The D1 adapter also creates these lazily
-- (CREATE TABLE IF NOT EXISTS) on first request; applying it here makes the
-- schema explicit and deploy-time.
CREATE TABLE IF NOT EXISTS characters (
    slug TEXT PRIMARY KEY,
    data TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS seed_index (
    semilla TEXT NOT NULL,
    faccion TEXT NOT NULL,
    rango   TEXT NOT NULL,
    slug    TEXT NOT NULL,
    PRIMARY KEY (semilla, faccion, rango)
);

CREATE TABLE IF NOT EXISTS squads (
    slug TEXT PRIMARY KEY,
    data TEXT NOT NULL
);
