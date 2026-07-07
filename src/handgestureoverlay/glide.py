"""Cursor glide: upsamples engine cursor targets to a smooth 60Hz.

The engine emits MoveCursor targets at inference rate (which may be well
below 30 FPS on slower CPUs). Injecting those directly makes the cursor jump
in visible steps. The glide thread eases the real cursor toward the latest
target every tick, giving visually smooth motion whose smoothness is
independent of inference rate, at the cost of a few tens of ms of settle.
"""

from __future__ import annotations

import threading
import time

from .actions import Action, MoveCursor


class CursorGlide:
    """Wraps an injector; intercepts MoveCursor into an eased 60Hz stream."""

    def __init__(self, injector, tick_hz: float = 60.0, approach: float = 0.55) -> None:
        self._injector = injector
        self._tick_s = 1.0 / tick_hz
        self._approach = approach
        self._lock = threading.Lock()
        self._target: tuple[float, float] | None = None
        self._pos: tuple[float, float] | None = None
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def execute(self, actions: list[Action]) -> None:
        passthrough = []
        for action in actions:
            if isinstance(action, MoveCursor):
                with self._lock:
                    self._target = (float(action.x), float(action.y))
                    if self._pos is None:  # first target: snap, don't glide
                        self._pos = self._target
            else:
                passthrough.append(action)
        if passthrough:
            self._injector.execute(passthrough)

    def _loop(self) -> None:
        last_injected: tuple[int, int] | None = None
        while self._running:
            time.sleep(self._tick_s)
            with self._lock:
                if self._target is None or self._pos is None:
                    continue
                x = self._pos[0] + (self._target[0] - self._pos[0]) * self._approach
                y = self._pos[1] + (self._target[1] - self._pos[1]) * self._approach
                self._pos = (x, y)
            point = (round(x), round(y))
            if point != last_injected:
                last_injected = point
                self._injector.execute([MoveCursor(*point)])

    def stop(self) -> None:
        self._running = False
        self._thread.join(timeout=2.0)
