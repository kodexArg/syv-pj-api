"""JSON-blob codec shared by the durable adapters (sqlite, d1) — one shape, one place."""

from __future__ import annotations

import json
from dataclasses import asdict

from ...domain.entities import Appearance, Attributes, Character, Identity, Metadata, Milestone, Post, Squad


def encode(entity: Character | Squad) -> str:
    return json.dumps(asdict(entity), ensure_ascii=False)


def decode_character(data: str) -> Character:
    d = json.loads(data)
    return Character(
        identity=Identity(**d["identity"]),
        attributes=Attributes(**d["attributes"]),
        metadata=Metadata(**d["metadata"]),
        tags=list(d.get("tags", [])),
        story=d.get("story"),
        history=[Milestone(**m) for m in d.get("history", [])],
        extras=d.get("extras"),
        appearance=Appearance(**d["appearance"]) if d.get("appearance") else None,
        portrait=d.get("portrait"),
    )


def decode_squad(data: str) -> Squad:
    d = json.loads(data)
    return Squad(
        slug=d["slug"],
        name=d["name"],
        army=d["army"],
        metadata=Metadata(**d["metadata"]),
        constraints=dict(d.get("constraints") or {}),
        posts=[Post(**p) for p in d.get("posts", [])],
    )
