"""Wiring: camera -> HandFrames -> GestureEngine -> Actions -> SendInput.

Run with:  python -m handgestureoverlay.main
Stop with: Ctrl+C in the console. (Tray, hotkey, and Active/Standby arrive
in a later slice — this tracer bullet injects cursor movement immediately.)
"""

from __future__ import annotations

import time
from pathlib import Path

from .config import load_config
from .engine import GestureEngine
from .glide import CursorGlide
from .injector import SendInputInjector, primary_monitor_rect, set_dpi_awareness
from .tracking import HandTracker, ensure_model


def run() -> None:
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
    try:
        while True:
            frame = tracker.read()
            if frame is None:
                continue
            injector.execute(engine.process(frame))

            frames += 1
            now = time.monotonic()
            if now - fps_window_start >= 5.0:
                print(f"{frames / (now - fps_window_start):.1f} fps")
                frames = 0
                fps_window_start = now
    except KeyboardInterrupt:
        pass
    finally:
        injector.stop()
        tracker.close()


if __name__ == "__main__":
    run()
