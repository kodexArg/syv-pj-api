"""Portable, seeded randomness — the single home of every draw (ADR-006).

Reproducibility by seed: the same `(semilla, provided fields)` walking the phases
in fixed order yields the identical ephemeral. A stable SHA-256 of the seed string
feeds `random.Random`, so results are reproducible across processes (unlike the
salted built-in `hash()`).

"""

from __future__ import annotations

import hashlib
import random
from typing import Callable, Sequence, TypeVar

T = TypeVar("T")


class PortableRng:
    """Deterministic draws given a seed string. All probabilities are percentages."""

    def __init__(self, seed: str) -> None:
        self.seed = seed
        digest = hashlib.sha256(seed.encode("utf-8")).digest()
        self._random = random.Random(int.from_bytes(digest[:8], "big"))

    def random(self) -> float:
        """Uniform float in [0, 1)."""
        return self._random.random()

    def chance(self, pct: float) -> bool:
        """True with probability `pct` percent (portable percentage)."""
        return self._random.random() * 100.0 < pct

    def randint(self, low: int, high: int) -> int:
        """Uniform integer in [low, high]; tolerates an inverted range."""
        if low > high:
            low, high = high, low
        return self._random.randint(low, high)

    def gaussian_int(self, mu: float, sigma: float, low: int, high: int) -> int:
        """Integer near `mu` (a bell, std `sigma`), clamped to [low, high].

        The clamp turns the symmetric draw into a *truncated* normal: mass piles
        up around `mu` (the common case) and thins toward the bounds, where the
        clamp folds the rare tails onto `low`/`high` (the outliers).
        """
        if low > high:
            low, high = high, low
        value = round(self._random.gauss(mu, sigma))
        return max(low, min(high, value))

    def choice(self, seq: Sequence[T]) -> T:
        return self._random.choice(seq)

    def weighted_choice(self, items: Sequence[T], weight: Callable[[T], float]) -> T:
        """One item, drawn proportional to `weight`. Falls back to uniform if all weigh 0."""
        weights = [max(0.0, float(weight(i))) for i in items]
        if sum(weights) <= 0:
            return self._random.choice(items)
        return self._random.choices(items, weights=weights, k=1)[0]

    def weighted_sample(self, items: Sequence[T], weight: Callable[[T], float], k: int) -> list[T]:
        """Up to `k` distinct items, drawn without replacement, proportional to `weight`."""
        pool = list(items)
        chosen: list[T] = []
        for _ in range(min(k, len(pool))):
            weights = [max(0.0, float(weight(i))) for i in pool]
            if sum(weights) <= 0:
                idx = self._random.randrange(len(pool))
            else:
                idx = self._random.choices(range(len(pool)), weights=weights, k=1)[0]
            chosen.append(pool.pop(idx))
        return chosen
