"""Frames-in / actions-out tests for the cursor-movement tracer bullet."""

from __future__ import annotations

import random

from handgestureoverlay.actions import MoveCursor
from handgestureoverlay.engine import GestureEngine, MonitorRect
from handgestureoverlay.frames import Handedness
from handgestureoverlay.injector import RecordingInjector

from conftest import make_frame, make_hand


FRAME_MS = 33  # ~30 fps synthetic timeline


def drive(engine: GestureEngine, positions: list[tuple[float, float]], handedness=Handedness.RIGHT):
    """Feed a trajectory of index-tip positions; collect emitted actions."""
    injector = RecordingInjector()
    for i, pos in enumerate(positions):
        injector.execute(engine.process(make_frame(i * FRAME_MS, make_hand(handedness, pos))))
    return injector.actions


class TestActiveRegionMapping:
    def test_region_corners_reach_screen_corners(self, engine):
        # Users overshoot slightly past the region edge to hit a corner;
        # clamping turns the overshoot into an exact corner landing.
        actions = drive(engine, [(0.1, 0.15)] * 15 + [(0.9, 0.85)] * 15)
        assert MoveCursor(0, 0) in actions
        assert actions[-1] == MoveCursor(1919, 1079)

    def test_region_center_maps_to_screen_center(self, engine):
        actions = drive(engine, [(0.5, 0.5)] * 5)
        first = actions[0]
        assert abs(first.x - 960) <= 1 and abs(first.y - 540) <= 1

    def test_positions_outside_region_clamp_to_edges(self, engine):
        actions = drive(engine, [(0.05, 0.95)] * 30)
        assert actions[-1] == MoveCursor(0, 1079)

    def test_monitor_offset_respected(self, config):
        # Secondary monitor at negative virtual-screen coordinates.
        engine = GestureEngine(config, MonitorRect(x=-1280, y=-49, width=1280, height=800))
        actions = drive(engine, [(0.2, 0.25)] * 5)
        assert actions[0] == MoveCursor(-1280, -49)


class TestHandRoles:
    def test_no_hands_emits_nothing(self, engine):
        injector = RecordingInjector()
        injector.execute(engine.process(make_frame(0)))
        assert injector.actions == []

    def test_command_hand_alone_does_not_move_cursor(self, engine):
        # Left hand is the Command Hand under default config.
        actions = drive(engine, [(0.3, 0.3), (0.6, 0.6)], handedness=Handedness.LEFT)
        assert actions == []

    def test_cursor_hand_works_alone(self, engine):
        actions = drive(engine, [(0.5, 0.5)] * 3)
        assert len(actions) >= 1

    def test_cursor_hand_configurable_to_left(self, config, monitor):
        from dataclasses import replace

        engine = GestureEngine(replace(config, cursor_hand=Handedness.LEFT), monitor)
        actions = drive(engine, [(0.5, 0.5)] * 3, handedness=Handedness.LEFT)
        assert len(actions) >= 1


class TestJitterStability:
    def test_stationary_jittery_hand_produces_no_drift(self, engine):
        """A hand trembling around a fixed point must not wander the cursor.

        Jitter amplitude 0.002 normalized (typical MediaPipe landmark noise
        when still, ~6px raw through the Active Region gain) must smooth to
        under 2px of total movement once the filter has settled.
        """
        rng = random.Random(42)
        positions = [
            (0.5 + rng.uniform(-0.002, 0.002), 0.5 + rng.uniform(-0.002, 0.002))
            for _ in range(120)
        ]
        actions = drive(engine, positions)
        settled = [a for a in actions if isinstance(a, MoveCursor)][10:]
        xs = [a.x for a in settled] or [960]
        ys = [a.y for a in settled] or [540]
        assert max(xs) - min(xs) <= 2
        assert max(ys) - min(ys) <= 2

    def test_fast_movement_is_followed_responsively(self, engine):
        """A fast sweep across the region must land near the target quickly —
        the speed-adaptive filter must not lag far behind."""
        sweep = [(0.2 + i * 0.06, 0.5) for i in range(11)]  # 0.2 -> 0.8 in ~330ms
        actions = drive(engine, sweep + [(0.8, 0.5)] * 10)
        final = actions[-1]
        assert isinstance(final, MoveCursor)
        assert final.x > 1900  # reached (near) the right edge

    def test_no_duplicate_moves_for_identical_position(self, engine):
        actions = drive(engine, [(0.5, 0.5)] * 60)
        # After settling, identical positions emit no redundant MoveCursor.
        assert len(actions) < 10


class TestTeleportGate:
    def test_single_frame_spurious_detection_never_moves_cursor(self, engine):
        """A one-frame hallucinated hand far from the real one must not
        teleport the cursor."""
        steady = [(0.5, 0.5)] * 20
        actions = drive(engine, steady + [(0.9, 0.1)] + steady)
        for a in actions:
            assert abs(a.x - 960) < 50 and abs(a.y - 540) < 50

    def test_sustained_jump_is_followed_after_one_frame(self, engine):
        """A genuine instant relocation (gate held one frame, then confirmed)
        must reach the new position."""
        actions = drive(engine, [(0.4, 0.4)] * 10 + [(0.65, 0.6)] * 20)
        final = actions[-1]
        # (0.65, 0.6) in region {0.35..0.68 x isn't the test config} — the
        # test config region is 0.2..0.8 / 0.25..0.75: u=(0.65-0.2)/0.6=0.75
        assert abs(final.x - round(0.75 * 1919)) <= 2
        assert abs(final.y - round(0.70 * 1079)) <= 2
