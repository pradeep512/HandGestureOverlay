"""The gesture engine: a pure, deterministic map from HandFrames to Actions.

No camera, no MediaPipe, no Windows APIs, no wall clock — time comes from
frame timestamps. All gesture state machines live here.

This slice implements cursor movement only: the Cursor Hand's index fingertip,
filtered by One Euro, mapped from the Active Region onto the target monitor.
"""

from __future__ import annotations

from dataclasses import dataclass

from .actions import Action, MoveCursor
from .config import Config
from .frames import INDEX_TIP, HandFrame
from .one_euro import OneEuroFilter


@dataclass(frozen=True)
class MonitorRect:
    """Pixel bounds of the monitor the Active Region currently maps to,
    in virtual-screen coordinates (may be negative on secondary monitors)."""

    x: int
    y: int
    width: int
    height: int


class GestureEngine:
    def __init__(self, config: Config, monitor: MonitorRect) -> None:
        self._config = config
        self._monitor = monitor
        self._filter_x = OneEuroFilter(config.one_euro_min_cutoff, config.one_euro_beta)
        self._filter_y = OneEuroFilter(config.one_euro_min_cutoff, config.one_euro_beta)
        self._last_emitted: tuple[int, int] | None = None

    def process(self, frame: HandFrame) -> list[Action]:
        cursor_hand = frame.hand(self._config.cursor_hand)
        if cursor_hand is None:
            # Cursor position holds where it was; nothing to emit.
            return []

        tip = cursor_hand.landmarks[INDEX_TIP]
        fx = self._filter_x.apply(tip.x, frame.timestamp_ms)
        fy = self._filter_y.apply(tip.y, frame.timestamp_ms)

        x, y = self._map_to_monitor(fx, fy)
        if self._last_emitted == (x, y):
            return []
        self._last_emitted = (x, y)
        return [MoveCursor(x, y)]

    def _map_to_monitor(self, fx: float, fy: float) -> tuple[int, int]:
        """Active Region (mirrored-frame coords) -> monitor pixels, clamped.

        The frame is already mirrored upstream, so no axis flip happens here:
        larger fx is already 'toward the user's right' on screen.
        """
        region = self._config.active_region
        u = _clamp01((fx - region.left) / (region.right - region.left))
        v = _clamp01((fy - region.top) / (region.bottom - region.top))
        mon = self._monitor
        return (
            mon.x + round(u * (mon.width - 1)),
            mon.y + round(v * (mon.height - 1)),
        )


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))
