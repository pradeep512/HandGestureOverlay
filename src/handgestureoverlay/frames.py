"""Landmark frames: the plain-data boundary between tracking and the gesture engine.

Everything upstream (camera, MediaPipe) produces these; the gesture engine
consumes only these. Tests build them synthetically.

Coordinates are normalized 0..1 in the *mirrored* camera frame (Mirror Mode:
the frame is flipped horizontally before landmark detection, so x grows
toward the user's right as seen on screen, and MediaPipe handedness labels
match the user's physical hands).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Handedness(Enum):
    LEFT = "left"
    RIGHT = "right"


# MediaPipe hand landmark indices used by the engine.
WRIST = 0
INDEX_TIP = 8
MIDDLE_MCP = 9


@dataclass(frozen=True)
class Landmark:
    x: float
    y: float
    z: float = 0.0


@dataclass(frozen=True)
class Hand:
    handedness: Handedness
    landmarks: tuple[Landmark, ...]  # 21 points, MediaPipe topology


@dataclass(frozen=True)
class HandFrame:
    """One camera frame's worth of tracked hands."""

    timestamp_ms: int
    hands: tuple[Hand, ...]

    def hand(self, handedness: Handedness) -> Hand | None:
        for hand in self.hands:
            if hand.handedness is handedness:
                return hand
        return None
