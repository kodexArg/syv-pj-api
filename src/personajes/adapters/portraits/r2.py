"""`PortraitStore` over a Cloudflare R2 binding (`env.RETRATOS`), driven from Pyodide.

Keys are `retratos/<slug>`; the content type travels as R2 `httpMetadata`.
"""

from __future__ import annotations

_PREFIX = "retratos/"


class R2PortraitStore:
    def __init__(self, bucket) -> None:
        # `bucket` is the JS R2Bucket binding, a Pyodide JsProxy.
        self._bucket = bucket

    async def put(self, slug: str, data: bytes, content_type: str) -> None:
        from js import Object, Uint8Array  # Pyodide-only: imported lazily
        from pyodide.ffi import to_js

        body = Uint8Array.new(to_js(memoryview(data)))
        options = to_js({"httpMetadata": {"contentType": content_type}}, dict_converter=Object.fromEntries)
        await self._bucket.put(_PREFIX + slug, body, options)

    async def get(self, slug: str) -> tuple[bytes, str] | None:
        obj = await self._bucket.get(_PREFIX + slug)
        if obj is None:
            return None
        buffer = await obj.arrayBuffer()
        content_type = obj.httpMetadata.contentType if obj.httpMetadata else None
        # Recent Pyodide hands the ArrayBuffer over as a memoryview; older ones as a JsBuffer.
        data = bytes(buffer) if isinstance(buffer, memoryview) else buffer.to_bytes()
        return data, content_type or "application/octet-stream"
