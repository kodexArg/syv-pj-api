from __future__ import annotations


def category_of(tag: str) -> str:
    return tag.split("/", 1)[0]


def slug_of(tag: str) -> str:
    return tag.rsplit("/", 1)[-1]


def with_category(tags: list[str], category: str) -> list[str]:
    prefix = category + "/"
    return [t for t in tags if t == category or t.startswith(prefix)]


def with_prefix(tags: list[str], prefix: str) -> list[str]:
    p = prefix + "/"
    return [t for t in tags if t == prefix or t.startswith(p)]


def dedupe_last_wins(tags: list[str]) -> list[str]:
    seen_from_right: set[str] = set()
    out: list[str] = []
    for tag in reversed(tags):
        if tag in seen_from_right:
            continue
        seen_from_right.add(tag)
        out.append(tag)
    out.reverse()
    return out
