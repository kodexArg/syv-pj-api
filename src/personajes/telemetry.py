"""Per-request timing for the `Server-Timing` header (stdlib only).

The D1 adapter records each query; the app middleware writes the totals. On Workers
the clock only advances across I/O, so `app` mostly measures waiting (D1, R2), not CPU.
"""

from __future__ import annotations

import time
from contextvars import ContextVar
from dataclasses import dataclass


@dataclass
class _Stats:
    queries: int = 0
    seconds: float = 0.0


_current: ContextVar[_Stats | None] = ContextVar("syv_request_stats", default=None)
guard_ms: ContextVar[float | None] = ContextVar("syv_guard_ms", default=None)


def start() -> _Stats:
    stats = _Stats()
    _current.set(stats)
    return stats


class query:
    """`async with telemetry.query():` around one storage round trip."""

    async def __aenter__(self):
        self._t = time.perf_counter()

    async def __aexit__(self, *exc):
        stats = _current.get()
        if stats is not None:
            stats.queries += 1
            stats.seconds += time.perf_counter() - self._t
