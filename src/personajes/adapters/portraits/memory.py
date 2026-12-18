"""In-memory `PortraitStore` for tests."""

from __future__ import annotations


class InMemoryPortraitStore:
    def __init__(self) -> None:
        self._items: dict[str, tuple[bytes, str]] = {}

    async def put(self, slug: str, data: bytes, content_type: str) -> None:
        self._items[slug] = (bytes(data), content_type)

    async def get(self, slug: str) -> tuple[bytes, str] | None:
        return self._items.get(slug)
