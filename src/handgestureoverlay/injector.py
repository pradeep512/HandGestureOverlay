"""Input injection via raw SendInput (ctypes). Deliberately not PyAutoGUI —
see ADR 0001: deprecated APIs underneath, no X1/X2 or virtual-screen support.

Absolute cursor moves are normalized to 0..65535 across the *virtual screen*
(all monitors, including negative origins), per SendInput's contract.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes

from .actions import Action, MoveCursor

_INPUT_MOUSE = 0
_MOUSEEVENTF_MOVE = 0x0001
_MOUSEEVENTF_ABSOLUTE = 0x8000
_MOUSEEVENTF_VIRTUALDESK = 0x4000

_SM_XVIRTUALSCREEN = 76
_SM_YVIRTUALSCREEN = 77
_SM_CXVIRTUALSCREEN = 78
_SM_CYVIRTUALSCREEN = 79


class _MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(wintypes.ULONG)),
    ]


class _INPUT(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [("mi", _MOUSEINPUT)]

    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", _U)]


class SendInputInjector:
    def __init__(self) -> None:
        self._user32 = ctypes.windll.user32
        self._refresh_virtual_screen()

    def _refresh_virtual_screen(self) -> None:
        metrics = self._user32.GetSystemMetrics
        self._vx = metrics(_SM_XVIRTUALSCREEN)
        self._vy = metrics(_SM_YVIRTUALSCREEN)
        self._vw = metrics(_SM_CXVIRTUALSCREEN)
        self._vh = metrics(_SM_CYVIRTUALSCREEN)

    def execute(self, actions: list[Action]) -> None:
        for action in actions:
            if isinstance(action, MoveCursor):
                self._move(action.x, action.y)

    def _move(self, x: int, y: int) -> None:
        # Normalize pixel coords to 0..65535 across the virtual screen.
        nx = round((x - self._vx) * 65535 / (self._vw - 1))
        ny = round((y - self._vy) * 65535 / (self._vh - 1))
        inp = _INPUT(
            type=_INPUT_MOUSE,
            mi=_MOUSEINPUT(
                dx=nx,
                dy=ny,
                mouseData=0,
                dwFlags=_MOUSEEVENTF_MOVE | _MOUSEEVENTF_ABSOLUTE | _MOUSEEVENTF_VIRTUALDESK,
                time=0,
                dwExtraInfo=None,
            ),
        )
        self._user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(_INPUT))


class RecordingInjector:
    """Test double: records actions instead of injecting them."""

    def __init__(self) -> None:
        self.actions: list[Action] = []

    def execute(self, actions: list[Action]) -> None:
        self.actions.extend(actions)


def set_dpi_awareness() -> None:
    """Mark the process Per-Monitor-V2 DPI aware so screen-space coordinates
    don't drift on scaled or mixed-DPI monitor setups."""
    DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4
    try:
        ctypes.windll.user32.SetProcessDpiAwarenessContext(
            DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2
        )
    except (AttributeError, OSError):  # pre-1703 Windows 10; best effort
        ctypes.windll.shcore.SetProcessDpiAwareness(2)


def primary_monitor_rect():
    """Pixel bounds of the primary monitor (origin is always 0,0)."""
    from .engine import MonitorRect

    user32 = ctypes.windll.user32
    return MonitorRect(x=0, y=0, width=user32.GetSystemMetrics(0), height=user32.GetSystemMetrics(1))
