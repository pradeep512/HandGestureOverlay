"""Vendored One Euro Filter (Casiez, Roussel & Vogel, CHI 2012).

Speed-adaptive low-pass: heavy smoothing at low velocity (kills idle jitter),
light smoothing at high velocity (keeps fast movement responsive).
Driven by frame timestamps, never wall clock.
"""

from __future__ import annotations

import math


class LowPass:
    def __init__(self) -> None:
        self._y: float | None = None

    def apply(self, value: float, alpha: float) -> float:
        if self._y is None:
            self._y = value
        else:
            self._y = alpha * value + (1.0 - alpha) * self._y
        return self._y


class OneEuroFilter:
    def __init__(self, min_cutoff: float = 1.0, beta: float = 0.0, d_cutoff: float = 1.0) -> None:
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff
        self._x = LowPass()
        self._dx = LowPass()
        self._last_t_ms: int | None = None
        self._last_raw: float | None = None

    @staticmethod
    def _alpha(cutoff: float, dt: float) -> float:
        tau = 1.0 / (2.0 * math.pi * cutoff)
        return 1.0 / (1.0 + tau / dt)

    def apply(self, value: float, timestamp_ms: int) -> float:
        if self._last_t_ms is None:
            self._last_t_ms = timestamp_ms
            self._last_raw = value
            self._dx.apply(0.0, 1.0)
            return self._x.apply(value, 1.0)

        dt = max((timestamp_ms - self._last_t_ms) / 1000.0, 1e-6)
        self._last_t_ms = timestamp_ms

        assert self._last_raw is not None
        velocity = (value - self._last_raw) / dt
        self._last_raw = value
        smoothed_velocity = self._dx.apply(velocity, self._alpha(self.d_cutoff, dt))

        cutoff = self.min_cutoff + self.beta * abs(smoothed_velocity)
        return self._x.apply(value, self._alpha(cutoff, dt))
