"""Helpers over the flat tag list (`personaje.tags[]`).

Tags use slash notation `<category>[/<subcategory>]/<slug>` (sistema-tags §2).
The list is NOT a multiset: on an exact repeat the last value wins.

Vault: #syv/tags · [[sistema-tags]]
"""

from __future__ import annotations


def category_of(tag: str) -> str:
    """First slash-segment — the semantic axis. `equipo/arma/fusil` -> `equipo`."""
    return tag.split("/", 1)[0]


def slug_of(tag: str) -> str:
    """Last slash-segment — the specific slug. `equipo/arma/fusil` -> `fusil`."""
    return tag.rsplit("/", 1)[-1]


def with_category(tags: list[str], category: str) -> list[str]:
    """Every tag whose first segment equals `category`."""
    prefix = category + "/"
    return [t for t in tags if t == category or t.startswith(prefix)]


def with_prefix(tags: list[str], prefix: str) -> list[str]:
    """Every tag starting with the slashed `prefix` (e.g. `especialidad/combate`)."""
    p = prefix + "/"
    return [t for t in tags if t == prefix or t.startswith(p)]


def dedupe_last_wins(tags: list[str]) -> list[str]:
    """Drop exact-duplicate tags keeping the LAST occurrence, preserving order."""
    seen_from_right: set[str] = set()
    out: list[str] = []
    for tag in reversed(tags):
        if tag in seen_from_right:
            continue
        seen_from_right.add(tag)
        out.append(tag)
    out.reverse()
    return out
