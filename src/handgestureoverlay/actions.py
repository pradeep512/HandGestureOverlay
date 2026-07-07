"""Abstract input actions: the plain-data boundary between the gesture engine
and Windows input injection. Tests assert on these; only the injector knows
about SendInput."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MoveCursor:
    """Move the pointer to absolute virtual-screen pixel coordinates."""

    x: int
    y: int


Action = MoveCursor  # union grows as later slices add buttons, scroll, keys
