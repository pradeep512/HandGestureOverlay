"""Shared test builders: synthetic HandFrames in, actions out.

House style (per PRD): tests drive the gesture engine with synthetic landmark
frames and a controllable timeline, and assert on emitted actions via the
RecordingInjector. No camera, no MediaPipe, no Windows APIs, no sleeps.
"""

from __future__ import annotations

import pytest

from handgestureoverlay.config import ActiveRegion, Config
from handgestureoverlay.engine import GestureEngine, MonitorRect
from handgestureoverlay.frames import Hand, Handedness, HandFrame, Landmark


def make_hand(handedness: Handedness, index_tip: tuple[float, float]) -> Hand:
    """A 21-landmark hand with every point at the index-tip position except
    where a test needs otherwise. Good enough for cursor-movement tests."""
    x, y = index_tip
    return Hand(handedness=handedness, landmarks=tuple(Landmark(x, y) for _ in range(21)))


def make_frame(t_ms: int, *hands: Hand) -> HandFrame:
    return HandFrame(timestamp_ms=t_ms, hands=tuple(hands))


@pytest.fixture
def config() -> Config:
    return Config(
        camera_index=0,
        cursor_hand=Handedness.RIGHT,
        active_region=ActiveRegion(left=0.2, top=0.25, right=0.8, bottom=0.75),
        one_euro_min_cutoff=0.15,
        one_euro_beta=5.0,
    )


@pytest.fixture
def monitor() -> MonitorRect:
    return MonitorRect(x=0, y=0, width=1920, height=1080)


@pytest.fixture
def engine(config: Config, monitor: MonitorRect) -> GestureEngine:
    return GestureEngine(config, monitor)
