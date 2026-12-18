"""The portrait port — where character photos live (R2 on the Worker, files locally)."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class PortraitStore(Protocol):
    async def put(self, slug: str, data: bytes, content_type: str) -> None:
        """Store (or replace) the portrait of `slug`."""

    async def get(self, slug: str) -> tuple[bytes, str] | None:
        """`(bytes, content_type)` of the portrait of `slug`, or None."""
