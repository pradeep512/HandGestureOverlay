# Python + MediaPipe Tasks for a Windows overlay app

We need webcam-based two-hand tracking on Windows 11 with real-time landmark inference. MediaPipe Tasks `HandLandmarker` (Apache-2.0, `num_hands=2`) is effectively the only serious no-extra-hardware option, and its bindings are Python-first — so the app is Python 3.11+, despite Python being an unusual choice for a Windows overlay/tray app. C#/WPF would give nicer packaging and native overlay APIs but requires awkward interop (Python microservice or C++ bridge) to reach the tracking model; we chose iteration speed over packaging polish. Performance is dominated by the ML inference, which is native code either way.

## Consequences

- The old `mediapipe.solutions.hands` API is deprecated and broken in recent packages — use `mediapipe.tasks.python.vision.HandLandmarker` only.
- Input injection is raw `SendInput` via ctypes (our own wrapper), not PyAutoGUI — PyAutoGUI uses deprecated `mouse_event`, fails on fullscreen/DirectX apps, and lacks clean X1/X2 button and virtual-screen absolute-coordinate support.
- Overlay + tray is PyQt6 (transparent click-through always-on-top windows, tray menu, camera-preview widget).
- Cursor smoothing is a vendored One Euro Filter (~40 lines).
- Distribution starts as a venv; PyInstaller single-exe packaging is deferred until wanted.
- Fallback if webcam precision proves insufficient: Ultraleap Leap Motion 2 hardware (~$99), not a different webcam model.
