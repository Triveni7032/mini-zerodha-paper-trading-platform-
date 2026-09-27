"""Sliding-window indicators for chart display. These operate on plain floats
(prices as displayed), not Decimal — precision to the paisa doesn't matter for
a moving average line on a chart. Each is O(1) amortised per new price.
"""

from __future__ import annotations

from collections import deque
from typing import Callable, Sequence


class SlidingWindowSMA:
    """Streaming simple moving average: a running sum, dropping the oldest value."""

    def __init__(self, window: int):
        if window < 1:
            raise ValueError("window must be >= 1")

        self.window = window
        self._buf: deque[float] = deque()
        self._sum = 0.0

    def update(self, price: float) -> float | None:
        self._buf.append(price)
        self._sum += price

        if len(self._buf) > self.window:
            self._sum -= self._buf.popleft()

        return (
            self._sum / self.window
            if len(self._buf) == self.window
            else None
        )


def sma(
    values: Sequence[float],
    window: int,
) -> list[float | None]:
    s = SlidingWindowSMA(window)
    return [s.update(v) for v in values]


def ema(
    values: Sequence[float],
    window: int,
) -> list[float | None]:
    """Exponential moving average, seeded with the SMA of the first window values."""

    k = 2 / (window + 1)
    out: list[float | None] = []

    seed_sum = 0.0
    prev = None

    for i, v in enumerate(values):
        if prev is None:
            seed_sum += v

            if i + 1 == window:
                prev = seed_sum / window
                out.append(prev)
            else:
                out.append(None)

        else:
            prev = v * k + prev * (1 - k)
            out.append(prev)

    return out


def _sliding_extreme(
    values: Sequence[float],
    window: int,
    dominates: Callable[[float, float], bool],
) -> list[float | None]:

    """Monotonic deque of indices.
    `dominates(new, old)` -> old can never be the answer again.
    """

    if window < 1:
        raise ValueError("window must be >= 1")

    dq: deque[int] = deque()
    out: list[float | None] = []

    for i, v in enumerate(values):

        while dq and dominates(v, values[dq[-1]]):
            dq.pop()

        dq.append(i)

        if dq[0] <= i - window:
            dq.popleft()

        out.append(
            values[dq[0]]
            if i >= window - 1
            else None
        )

    return out


def sliding_window_max(
    values: Sequence[float],
    window: int,
) -> list[float | None]:
    return _sliding_extreme(
        values,
        window,
        lambda new, old: new >= old,
    )


def sliding_window_min(
    values: Sequence[float],
    window: int,
) -> list[float | None]:
    return _sliding_extreme(
        values,
        window,
        lambda new, old: new <= old,
    )


def trend_signal(
    closes: Sequence[float],
    short: int = 20,
    long: int = 50,
) -> str:
    """Classic moving-average crossover read-out."""

    s = sma(closes, short)[-1:]
    l = sma(closes, long)[-1:]

    if not s or not l or s[0] is None or l[0] is None:
        return "Not enough data"

    return (
        "Uptrend (short average above long)"
        if s[0] > l[0]
        else "Downtrend (short average below long)"
    )