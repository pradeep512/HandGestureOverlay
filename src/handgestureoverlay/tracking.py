"""Camera + MediaPipe adapter: produces HandFrames, knows nothing else.

Uses MediaPipe Tasks HandLandmarker (the deprecated `solutions.hands` API is
off-limits — ADR 0001). Frames are mirrored (horizontal flip) before
detection, which is what makes Mirror Mode hold and makes MediaPipe's
handedness labels match the user's physical hands.
"""

from __future__ import annotations

import threading
import time
import urllib.request
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import (
    HandLandmarker,
    HandLandmarkerOptions,
    RunningMode,
)

from .frames import Hand, Handedness, HandFrame, Landmark

_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/latest/hand_landmarker.task"
)


def ensure_model(models_dir: Path) -> Path:
    """Download the hand_landmarker model on first run (kept out of git)."""
    model_path = models_dir / "hand_landmarker.task"
    if not model_path.exists():
        models_dir.mkdir(parents=True, exist_ok=True)
        print(f"Downloading hand landmark model to {model_path} ...")
        urllib.request.urlretrieve(_MODEL_URL, model_path)
    return model_path


class _FrameGrabber:
    """Reads the camera on its own thread, always holding the latest frame,
    so camera exposure time doesn't serialize with landmark inference."""

    def __init__(self, capture: cv2.VideoCapture) -> None:
        self._capture = capture
        self._lock = threading.Condition()
        self._frame = None
        self._seq = 0
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _loop(self) -> None:
        while self._running:
            ok, frame = self._capture.read()
            if not ok:
                continue
            with self._lock:
                self._frame = frame
                self._seq += 1
                self._lock.notify_all()

    def latest(self, after_seq: int, timeout: float = 1.0):
        """Block until a frame newer than after_seq exists; return (frame, seq)."""
        with self._lock:
            self._lock.wait_for(lambda: self._seq > after_seq, timeout=timeout)
            return self._frame, self._seq

    def stop(self) -> None:
        self._running = False
        self._thread.join(timeout=2.0)


class HandTracker:
    """Owns the webcam and the landmarker; yields HandFrames."""

    def __init__(self, camera_index: int, model_path: Path) -> None:
        # MSMF reads faster than DSHOW here. Do NOT set resolution/fps
        # properties on MSMF — each set() triggers a ~30s stream
        # renegotiation, and the default is already 640x480@30.
        capture = cv2.VideoCapture(camera_index, cv2.CAP_MSMF)
        if not capture.isOpened():
            raise RuntimeError(f"Cannot open camera index {camera_index}")
        self._capture = capture
        self._grabber = _FrameGrabber(capture)
        self._last_seq = 0
        self._landmarker = HandLandmarker.create_from_options(
            HandLandmarkerOptions(
                base_options=BaseOptions(model_asset_path=str(model_path)),
                running_mode=RunningMode.VIDEO,
                num_hands=2,
                # Defaults (0.5) let through spurious detections that
                # teleport the cursor; be stricter about what counts as a hand.
                min_hand_detection_confidence=0.6,
                min_hand_presence_confidence=0.6,
                min_tracking_confidence=0.6,
            )
        )
        self._start = time.monotonic()
        self._last_timestamp_ms = -1
        self.last_mirrored_bgr = None  # for the debug view only

    def read(self) -> HandFrame | None:
        bgr, seq = self._grabber.latest(self._last_seq)
        if bgr is None or seq == self._last_seq:
            return None
        self._last_seq = seq
        # detect_for_video requires *strictly* increasing timestamps; integer
        # truncation can yield the same millisecond twice, so enforce it.
        timestamp_ms = max(
            int((time.monotonic() - self._start) * 1000),
            self._last_timestamp_ms + 1,
        )
        self._last_timestamp_ms = timestamp_ms

        mirrored = cv2.flip(bgr, 1)
        self.last_mirrored_bgr = mirrored
        rgb = cv2.cvtColor(mirrored, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self._landmarker.detect_for_video(image, timestamp_ms)

        hands = []
        for handedness_list, landmark_list in zip(result.handedness, result.hand_landmarks):
            # MediaPipe's handedness assumes an unmirrored image; our frames
            # are flipped for Mirror Mode, so the label comes back inverted.
            # Invert it so Hand.handedness is the user's physical hand
            # (verified empirically against a live user).
            label = handedness_list[0].category_name.lower()
            physical = Handedness.LEFT if label == "right" else Handedness.RIGHT
            hands.append(
                Hand(
                    handedness=physical,
                    landmarks=tuple(Landmark(lm.x, lm.y, lm.z) for lm in landmark_list),
                )
            )
        return HandFrame(timestamp_ms=timestamp_ms, hands=tuple(hands))

    def close(self) -> None:
        self._grabber.stop()
        self._capture.release()
        self._landmarker.close()
