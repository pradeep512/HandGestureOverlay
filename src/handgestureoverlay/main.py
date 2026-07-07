"""Wiring: camera -> HandFrames -> GestureEngine -> Actions -> SendInput.

Run with:  python -m handgestureoverlay.main [--debug]
Stop with: Ctrl+C in the console (or q in the debug window).

--debug opens a window showing the mirrored camera view, the Active Region
box, and the tracked index fingertip; on exit it prints the observed
fingertip range as suggested active_region values for config.toml.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

from .config import load_config
from .engine import GestureEngine
from .glide import CursorGlide
from .injector import SendInputInjector, primary_monitor_rect, set_dpi_awareness
from .tracking import HandTracker, ensure_model


def run(debug: bool = False) -> None:
    set_dpi_awareness()

    root = Path(__file__).resolve().parents[2]
    config = load_config(root / "config.toml")
    model_path = ensure_model(root / "models")

    tracker = HandTracker(config.camera_index, model_path)
    engine = GestureEngine(config, primary_monitor_rect())
    injector = CursorGlide(SendInputInjector())

    print("Tracking. Raise the Cursor Hand; Ctrl+C to quit.")
    frames = 0
    fps_window_start = time.monotonic()
    tip_range: list[float] | None = None  # [min_x, min_y, max_x, max_y]
    try:
        while True:
            frame = tracker.read()
            if frame is None:
                continue
            injector.execute(engine.process(frame))

            if debug:
                tip_range = _debug_view(tracker, engine, frame, config, tip_range)

            frames += 1
            now = time.monotonic()
            if now - fps_window_start >= 5.0:
                print(f"{frames / (now - fps_window_start):.1f} fps")
                frames = 0
                fps_window_start = now
    except (KeyboardInterrupt, _DebugQuit):
        pass
    finally:
        injector.stop()
        tracker.close()
        if tip_range is not None:
            print(
                "\nObserved Cursor Hand fingertip range — paste into config.toml"
                " (with a little margin) if this matches your comfortable area:\n"
                f"active_region = {{ left = {tip_range[0]:.2f}, top = {tip_range[1]:.2f},"
                f" right = {tip_range[2]:.2f}, bottom = {tip_range[3]:.2f} }}"
            )


class _DebugQuit(Exception):
    pass


def _debug_view(tracker, engine, frame, config, tip_range):
    import cv2

    from .frames import INDEX_TIP

    bgr = tracker.last_mirrored_bgr
    if bgr is None:
        return tip_range
    bgr = bgr.copy()
    h, w = bgr.shape[:2]
    region = config.active_region
    cv2.rectangle(
        bgr,
        (int(region.left * w), int(region.top * h)),
        (int(region.right * w), int(region.bottom * h)),
        (0, 200, 0),
        2,
    )
    cursor_hand = frame.hand(config.cursor_hand)
    if cursor_hand is not None:
        tip = cursor_hand.landmarks[INDEX_TIP]
        cv2.circle(bgr, (int(tip.x * w), int(tip.y * h)), 8, (0, 0, 255), -1)
        if tip_range is None:
            tip_range = [tip.x, tip.y, tip.x, tip.y]
        else:
            tip_range[0] = min(tip_range[0], tip.x)
            tip_range[1] = min(tip_range[1], tip.y)
            tip_range[2] = max(tip_range[2], tip.x)
            tip_range[3] = max(tip_range[3], tip.y)
    cv2.imshow("HandGestureOverlay debug (q to quit)", bgr)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        raise _DebugQuit
    return tip_range


if __name__ == "__main__":
    run(debug="--debug" in sys.argv)
