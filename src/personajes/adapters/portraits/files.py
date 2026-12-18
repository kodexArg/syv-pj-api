"""Local-dev `PortraitStore`: one file per slug plus its content type."""

from __future__ import annotations

from pathlib import Path


class FilePortraitStore:
    def __init__(self, base: str) -> None:
        self._base = Path(base).expanduser()

    async def put(self, slug: str, data: bytes, content_type: str) -> None:
        self._base.mkdir(parents=True, exist_ok=True)
        (self._base / slug).write_bytes(data)
        (self._base / f"{slug}.type").write_text(content_type)

    async def get(self, slug: str) -> tuple[bytes, str] | None:
        path = self._base / slug
        if not path.exists():
            return None
        return path.read_bytes(), (self._base / f"{slug}.type").read_text()
